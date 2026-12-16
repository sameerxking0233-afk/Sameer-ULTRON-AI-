package com.ultron.ai

import android.app.AlertDialog
import android.media.MediaPlayer
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.os.Bundle
import java.util.Locale
import java.io.File
import android.content.Context
import android.graphics.Color
import android.graphics.Typeface
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.widget.*
import android.os.Handler
import android.os.Looper
import java.util.UUID
import java.util.concurrent.Executors

class UltronChatPanel(context: Context) : FrameLayout(context) {

    private val prefs = context.getSharedPreferences("ultron_private_settings", Context.MODE_PRIVATE)
    private val secureStorage = UltronSecureStorage(context)
    private val executor = Executors.newSingleThreadExecutor()
    private val mainHandler = Handler(Looper.getMainLooper())
    private val sessionId = UUID.randomUUID().toString().take(32)
    private var tts: TextToSpeech? = null
    private var elevenPlayer: MediaPlayer? = null
    private var elevenAudioFile: File? = null
    @Volatile private var ttsReady = false
    private var pendingSpeech: Pair<String, String>? = null
    private var activeSpeechLocale: Locale? = null

    private var selectedAgent = "ultron"
    private var agents = listOf(
        UltronAgent("ultron", "ULTRON", "मुख्य AI नियंत्रक"),
        UltronAgent("venom", "VENOM", "साइबर सुरक्षा विशेषज्ञ"),
        UltronAgent("thor", "THOR", "फोन और डिवाइस सहायक"),
        UltronAgent("sunday", "SUNDAY", "दैनिक कार्य सहायक"),
        UltronAgent("jarvis", "JARVIS", "रिसर्च और ज्ञान विशेषज्ञ")
    )

    private val agentRow = LinearLayout(context)
    private val conversation = LinearLayout(context).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(dp(10), dp(8), dp(10), dp(8))
    }
    private val scroll = ScrollView(context)
    private val status = TextView(context)
    private val messageInput = EditText(context)
    private val sendButton = Button(context)
    private val agentButtons = mutableListOf<Button>()

    private fun dp(value: Int): Int =
        (value * resources.displayMetrics.density).toInt()

    private fun label(value: String, size: Float, color: Int): TextView {
        return TextView(context).apply {
            text = value
            textSize = size
            setTextColor(color)
        }
    }

    init {
        setBackgroundColor(Color.TRANSPARENT)
        initSpeechEngine()
        buildInterface()
        renderAgents()
        appendMessage("ULTRON", "सिस्टम तैयार है। पहले Settings में Backend URL और App Token सेट करें।")
        if (secureStorage.getAppToken().isNotBlank()) {
            loadAgents()
        }
    }

    private fun buildInterface() {
        val top = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(6), dp(4), dp(6), dp(4))
            setBackgroundColor(Color.argb(220, 12, 12, 18))
        }

        val title = label("AI TEAM", 13f, Color.RED).apply {
            setTypeface(null, Typeface.BOLD)
            gravity = Gravity.CENTER
        }
        top.addView(title, LinearLayout.LayoutParams(dp(72), dp(44)))

        val agentScroll = HorizontalScrollView(context).apply {
            isHorizontalScrollBarEnabled = false
        }
        agentRow.orientation = LinearLayout.HORIZONTAL
        agentScroll.addView(agentRow)
        top.addView(agentScroll, LinearLayout.LayoutParams(0, dp(48), 1f))

        val settings = Button(context).apply {
            text = "⚙"
            textSize = 18f
            setTextColor(Color.WHITE)
            setBackgroundColor(Color.rgb(75, 15, 22))
            setOnClickListener { showSettings() }
        }
        top.addView(settings, LinearLayout.LayoutParams(dp(52), dp(44)))

        addView(
            top,
            LayoutParams(LayoutParams.MATCH_PARENT, dp(56), Gravity.TOP)
        )

        val bottom = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(8), dp(5), dp(8), dp(5))
            setBackgroundColor(Color.argb(232, 7, 8, 13))
        }

        status.text = "● READY"
        status.textSize = 11f
        status.setTextColor(Color.rgb(255, 65, 75))
        bottom.addView(status, LinearLayout.LayoutParams(
            LayoutParams.MATCH_PARENT, dp(20)
        ))

        scroll.isFillViewport = true
        scroll.addView(conversation)
        bottom.addView(scroll, LinearLayout.LayoutParams(
            LayoutParams.MATCH_PARENT, 0, 1f
        ))

        val inputRow = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }

        messageInput.apply {
            hint = "ULTRON से कुछ पूछें..."
            textSize = 14f
            setTextColor(Color.WHITE)
            setHintTextColor(Color.LTGRAY)
            inputType = InputType.TYPE_CLASS_TEXT or
                InputType.TYPE_TEXT_FLAG_CAP_SENTENCES or
                InputType.TYPE_TEXT_FLAG_MULTI_LINE
            maxLines = 2
            setPadding(dp(10), dp(4), dp(10), dp(4))
            setBackgroundColor(Color.rgb(35, 35, 43))
        }
        inputRow.addView(messageInput, LinearLayout.LayoutParams(
            0, dp(46), 1f
        ))

        sendButton.apply {
            text = "SEND"
            textSize = 12f
            setTextColor(Color.WHITE)
            setBackgroundColor(Color.rgb(170, 20, 30))
            setOnClickListener { sendMessage() }
        }
        inputRow.addView(sendButton, LinearLayout.LayoutParams(
            dp(76), dp(46)
        ))

        bottom.addView(inputRow, LinearLayout.LayoutParams(
            LayoutParams.MATCH_PARENT, dp(48)
        ))

        addView(
            bottom,
            LayoutParams(LayoutParams.MATCH_PARENT, dp(190), Gravity.BOTTOM)
        )
    }

    private fun renderAgents() {
        (context as? MainActivity)?.setActiveAgent(selectedAgent)
        agentRow.removeAllViews()
        agentButtons.clear()

        agents.forEach { agent ->
            val button = Button(context).apply {
                text = agent.name
                textSize = 11f
                setTextColor(Color.WHITE)
                setPadding(dp(8), 0, dp(8), 0)
                setBackgroundColor(
                    if (agent.id == selectedAgent) Color.rgb(175, 20, 30)
                    else Color.rgb(38, 38, 46)
                )
                setOnClickListener {
                    selectedAgent = agent.id
                    renderAgents()
                    status.text = "● ${agent.name} SELECTED"
                    appendMessage("SYSTEM", "${agent.name} — ${agent.role}")
                }
            }
            agentButtons.add(button)
            agentRow.addView(button, LinearLayout.LayoutParams(
                dp(82), dp(42)
            ).apply {
                setMargins(dp(3), 0, dp(3), 0)
            })
        }
    }

    private fun appendMessage(who: String, message: String) {
        val line = label("$who: $message", 13f, Color.WHITE)
        line.setPadding(0, dp(3), 0, dp(3))
        conversation.addView(line)
        scroll.post { scroll.fullScroll(View.FOCUS_DOWN) }
    }

    private fun loadAgents() {
        val client = makeClient() ?: return
        status.text = "● CONNECTING..."
        executor.execute {
            try {
                val result = client.getAgents()
                mainHandler.post {
                    if (result.isNotEmpty()) {
                        agents = result
                        if (agents.none { it.id == selectedAgent }) {
                            selectedAgent = agents.first().id
                        }
                        renderAgents()
                    }
                    status.text = "● BACKEND CONNECTED"
                }
            } catch (e: Exception) {
                mainHandler.post {
                    status.text = "● CONNECTION ERROR"
                    appendMessage("SYSTEM", e.message ?: "Backend से कनेक्शन नहीं हुआ")
                }
            }
        }
    }

    private fun makeClient(): UltronApiClient? {
        val base = prefs.getString("base_url", "http://127.0.0.1:8000").orEmpty()
        val token = secureStorage.getAppToken()
        if (token.isBlank()) {
            status.text = "● TOKEN NOT SET"
            return null
        }
        return UltronApiClient(base, token)
    }

    private fun sendMessage() {
        val message = messageInput.text.toString().trim()
        if (message.isBlank()) return

        val requestAgentId = selectedAgent
        val client = makeClient()
        if (client == null) {
            appendMessage("SYSTEM", "पहले Settings में App Token सेट करें।")
            return
        }

        messageInput.setText("")
        appendMessage("YOU", message)
        status.text = "● ${requestAgentId.uppercase()} THINKING..."
        sendButton.isEnabled = false

        executor.execute {
            try {
                val reply = client.askAgent(requestAgentId, message, sessionId)
                val audio = try {
                    client.synthesize(reply, agentId = requestAgentId)
                } catch (voiceError: Exception) {
                    null
                }

                mainHandler.post {
                    appendMessage(requestAgentId.uppercase(), reply)
                    if (audio != null) {
                        status.text = "● ELEVENLABS VOICE"
                        playElevenLabsAudio(audio, reply, requestAgentId)
                    } else {
                        status.text = "● TEXT RESPONSE / VOICE FAILED"
                        speakReply(reply, requestAgentId)
                    }
                    sendButton.isEnabled = true
                }
            } catch (e: Exception) {
                mainHandler.post {
                    appendMessage("SYSTEM", e.message ?: "जवाब प्राप्त नहीं हुआ")
                    status.text = "● REQUEST FAILED"
                    sendButton.isEnabled = true
                }
            }
        }
    }

    private fun playElevenLabsAudio(audio: ByteArray, reply: String, agentId: String) {
        try {
            elevenPlayer?.release()
            elevenPlayer = null

            val audioFile = File.createTempFile("ultron-", ".mp3", context.cacheDir)
            elevenAudioFile = audioFile
            audioFile.writeBytes(audio)

            val player = MediaPlayer()
            elevenPlayer = player
            player.setDataSource(audioFile.absolutePath)

            player.setOnPreparedListener {
                MainActivity.setUltronSpeaking(true)
                it.start()
            }

            player.setOnCompletionListener {
                MainActivity.setUltronSpeaking(false)
                it.release()
                if (elevenPlayer === it) elevenPlayer = null
                if (elevenAudioFile == audioFile) elevenAudioFile = null
                audioFile.delete()
            }

            player.setOnErrorListener { mp, _, _ ->
                MainActivity.setUltronSpeaking(false)
                mp.release()
                if (elevenPlayer === mp) elevenPlayer = null
                if (elevenAudioFile == audioFile) elevenAudioFile = null
                audioFile.delete()
                status.text = "● ANDROID TTS FALLBACK"
                speakReply(reply, agentId)
                true
            }

            player.prepareAsync()
        } catch (e: Exception) {
            MainActivity.setUltronSpeaking(false)
            elevenPlayer?.release()
            elevenPlayer = null
            elevenAudioFile?.delete()
            elevenAudioFile = null
            status.text = "● ANDROID TTS FALLBACK"
            speakReply(reply, agentId)
        }
    }

    private fun initSpeechEngine() {
        tts = TextToSpeech(context) { result ->
            if (result == TextToSpeech.SUCCESS) {
                val engine = tts ?: return@TextToSpeech
                ttsReady = true

                engine.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                    override fun onStart(utteranceId: String?) {
                        mainHandler.post { MainActivity.setUltronSpeaking(true) }
                    }

                    override fun onDone(utteranceId: String?) {
                        mainHandler.post { MainActivity.setUltronSpeaking(false) }
                    }

                    override fun onError(utteranceId: String?) {
                        mainHandler.post { MainActivity.setUltronSpeaking(false) }
                    }
                })

                val queued = pendingSpeech
                pendingSpeech = null
                if (queued != null) speakReply(queued.first, queued.second)
            } else {
                ttsReady = false
            }
        }
    }

    private fun speakReply(reply: String, agentId: String) {
        if (reply.isBlank()) return
        val engine = tts
        if (!ttsReady || engine == null) {
            pendingSpeech = reply to agentId
            return
        }

        pendingSpeech = null
        if (!selectSpeechLanguage(engine, reply)) {
            MainActivity.setUltronSpeaking(false)
            status.text = "● HINDI/ENGLISH VOICE UNAVAILABLE"
            return
        }
        applyVoiceProfile(engine, agentId)
        MainActivity.setUltronSpeaking(false)
        val result = engine.speak(
            reply,
            TextToSpeech.QUEUE_FLUSH,
            Bundle(),
            "ultron-${UUID.randomUUID()}"
        )
        if (result == TextToSpeech.ERROR) {
            MainActivity.setUltronSpeaking(false)
            status.text = "● VOICE UNAVAILABLE"
        }
    }

    private fun selectSpeechLanguage(engine: TextToSpeech, text: String): Boolean {
        val hindiLetters = text.count { it in '\u0900'..'\u097F' }
        val englishLetters = text.count {
            it in 'A'..'Z' || it in 'a'..'z'
        }

        val languages = if (hindiLetters > englishLetters) {
            listOf(Locale("hi", "IN"), Locale("hi"), Locale("en", "IN"), Locale.US)
        } else {
            listOf(Locale("en", "IN"), Locale.US, Locale("hi", "IN"), Locale("hi"))
        }

        for (language in languages) {
            val result = engine.setLanguage(language)
            if (result >= TextToSpeech.LANG_AVAILABLE) {
                activeSpeechLocale = language
                return true
            }
        }
        activeSpeechLocale = null
        return false
    }

    private fun applyVoiceProfile(engine: TextToSpeech, agentId: String) {
        val agentKey = agentId.lowercase(Locale.ROOT)
        val voiceIndex = when (agentKey) {
            "venom" -> 1
            "thor" -> 2
            "sunday" -> 3
            "jarvis" -> 4
            else -> 0
        }

        val language = activeSpeechLocale
        if (language != null) {
            val availableVoices = engine.voices.orEmpty()
                .filter { it.locale.language == language.language }
                .distinctBy { it.name }
                .sortedWith(
                    compareByDescending<android.speech.tts.Voice> { it.quality }
                        .thenBy { it.latency }
                        .thenBy { it.name }
                )

            if (availableVoices.isNotEmpty()) {
                val selectedVoice = availableVoices[voiceIndex % availableVoices.size]
                val voiceResult = engine.setVoice(selectedVoice)
                if (voiceResult == TextToSpeech.ERROR) {
                    android.util.Log.w(
                        "ULTRON_TTS",
                        "Voice selection failed for $agentKey; keeping engine default."
                    )
                }
            }
        }

        val profile = when (agentKey) {
            "venom" -> 0.72f to 0.88f
            "thor" -> 0.92f to 1.02f
            "sunday" -> 1.18f to 0.96f
            "jarvis" -> 0.88f to 0.90f
            else -> 0.84f to 0.96f
        }
        engine.setPitch(profile.first)
        engine.setSpeechRate(profile.second)
    }

    override fun onDetachedFromWindow() {
        MainActivity.setUltronSpeaking(false)
        elevenPlayer?.let { player ->
            try {
                player.setOnPreparedListener(null)
                player.setOnCompletionListener(null)
                player.setOnErrorListener(null)
                try { player.stop() } catch (_: Exception) { }
            } finally {
                player.release()
            }
        }
        elevenPlayer = null
        elevenAudioFile?.delete()
        elevenAudioFile = null
        tts?.stop()
        tts?.shutdown()
        tts = null
        ttsReady = false
        pendingSpeech = null
        super.onDetachedFromWindow()
    }

    private fun showSettings() {
        val form = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(8), dp(20), dp(4))
        }

        form.addView(label("Backend URL", 13f, Color.DKGRAY))
        val urlInput = EditText(context).apply {
            setSingleLine(true)
            setText(prefs.getString("base_url", "http://127.0.0.1:8000"))
            hint = "http://127.0.0.1:8000"
        }
        form.addView(urlInput)

        form.addView(label("App Token (गुप्त)", 13f, Color.DKGRAY))
        val tokenInput = EditText(context).apply {
            setSingleLine(true)
            inputType = InputType.TYPE_CLASS_TEXT or
                InputType.TYPE_TEXT_VARIATION_PASSWORD
            setText(secureStorage.getAppToken())
            hint = "अपना App Token यहाँ भरें"
        }
        form.addView(tokenInput)

        val dialog = AlertDialog.Builder(context)
            .setTitle("ULTRON SETTINGS")
            .setView(form)
            .setNegativeButton("CANCEL", null)
            .setPositiveButton("SAVE", null)
            .create()

        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val url = urlInput.text.toString().trim().trimEnd('/')
                val token = tokenInput.text.toString().trim()

                val parsedUrl = runCatching { java.net.URI(url) }.getOrNull()
                val scheme = parsedUrl?.scheme?.lowercase(Locale.ROOT)
                val host = parsedUrl?.host?.lowercase(Locale.ROOT)
                val validUrl = parsedUrl != null &&
                    parsedUrl.userInfo == null &&
                    parsedUrl.query == null &&
                    parsedUrl.fragment == null &&
                    parsedUrl.port in -1..65535 &&
                    (
                        (scheme == "https" && !host.isNullOrBlank()) ||
                        (scheme == "http" && host in setOf("127.0.0.1", "localhost"))
                    )

                if (!validUrl) {
                    Toast.makeText(context, "सही Backend URL भरें", Toast.LENGTH_SHORT).show()
                    return@setOnClickListener
                }
                if (token.isBlank()) {
                    Toast.makeText(context, "App Token खाली है", Toast.LENGTH_SHORT).show()
                    return@setOnClickListener
                }

                if (!secureStorage.saveAppToken(token)) {
                    Toast.makeText(context, "Token सुरक्षित सेव नहीं हुआ। पुराना Token सुरक्षित रखा गया है।", Toast.LENGTH_LONG).show()
                    return@setOnClickListener
                }

                appendMessage("SYSTEM", "APP TOKEN FINGERPRINT: ${secureStorage.getTokenFingerprint()}")

                prefs.edit()
                    .putString("base_url", url)
                    .apply()

                dialog.dismiss()
                appendMessage("SYSTEM", "सेटिंग सेव हो गई। Backend कनेक्शन जाँचा जा रहा है।")
                loadAgents()
            }
        }
        dialog.show()
    }
}
