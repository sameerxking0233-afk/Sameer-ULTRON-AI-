package com.ultron.ai

import android.app.Activity
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.graphics.Color
import android.graphics.Typeface
import android.view.Gravity
import android.view.View
import android.widget.*
import android.content.Context
import java.util.concurrent.Executors

class CodingRoomActivity : Activity() {

    private val prefs by lazy {
        getSharedPreferences("ultron_private_settings", Context.MODE_PRIVATE)
    }
    private val secureStorage by lazy { UltronSecureStorage(this) }
    private val executor = Executors.newSingleThreadExecutor()
    private val mainHandler = Handler(Looper.getMainLooper())

    private lateinit var content: LinearLayout
    private lateinit var status: TextView
    private lateinit var pathLabel: TextView
    private lateinit var upButton: Button
    private lateinit var refreshButton: Button

    private var currentPath = "."
    private var showingFile = false
    private var requestGeneration = 0

    private fun dp(value: Int): Int =
        (value * resources.displayMetrics.density).toInt()

    private fun makeLabel(
        value: String,
        size: Float = 14f,
        color: Int = Color.WHITE
    ) = TextView(this).apply {
        text = value
        textSize = size
        setTextColor(color)
    }

    private fun makeButton(value: String, action: () -> Unit) =
        Button(this).apply {
            text = value
            textSize = 11f
            setTextColor(Color.WHITE)
            setBackgroundColor(Color.rgb(105, 18, 28))
            setOnClickListener { action() }
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(10), dp(8), dp(10), dp(8))
            setBackgroundColor(Color.rgb(8, 9, 15))
        }

        val toolbar = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }

        toolbar.addView(
            makeLabel("ULTRON CODING ROOM", 18f).apply {
                typeface = Typeface.DEFAULT_BOLD
            },
            LinearLayout.LayoutParams(0, dp(48), 1f)
        )

        toolbar.addView(
            makeButton("CLOSE") { finish() },
            LinearLayout.LayoutParams(dp(82), dp(44))
        )
        root.addView(toolbar)

        val navigation = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }

        upButton = makeButton("UP") { navigateUp() }
        navigation.addView(upButton, LinearLayout.LayoutParams(dp(70), dp(42)))

        pathLabel = makeLabel(".", 12f, Color.LTGRAY).apply {
            setPadding(dp(8), 0, dp(8), 0)
        }
        navigation.addView(
            pathLabel,
            LinearLayout.LayoutParams(0, dp(42), 1f)
        )

        refreshButton = makeButton("REFRESH") { loadDirectory(currentPath) }
        navigation.addView(
            refreshButton,
            LinearLayout.LayoutParams(dp(92), dp(42))
        )
        root.addView(navigation)

        status = makeLabel("Connecting to project...", 12f, Color.rgb(255, 85, 95))
        status.setPadding(dp(4), dp(8), dp(4), dp(8))
        root.addView(status)

        val scroll = ScrollView(this).apply {
            isFillViewport = true
        }
        content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(4), dp(4), dp(4), dp(16))
        }
        scroll.addView(content)
        root.addView(
            scroll,
            LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                0,
                1f
            )
        )

        setContentView(root)

        if (secureStorage.getAppToken().isBlank()) {
            status.text = "App Token सेट नहीं है। पहले ULTRON Settings खोलें।"
            return
        }

        loadDirectory(".")
    }

    private fun makeClient(): UltronApiClient {
        val url = prefs.getString(
            "base_url",
            "http://127.0.0.1:8000"
        ).orEmpty()
        val token = secureStorage.getAppToken()
        if (token.isBlank()) throw IllegalStateException("App Token सेट नहीं है")
        return UltronApiClient(url, token)
    }

    private fun loadDirectory(path: String) {
        val generation = ++requestGeneration
        showingFile = false
        currentPath = path
        pathLabel.text = path
        upButton.isEnabled = path != "."
        status.text = "Loading project files..."
        content.removeAllViews()

        executor.execute {
            try {
                val entries = makeClient().getCodingRoomTree(path)
                mainHandler.post {
                    if (generation != requestGeneration || isFinishing) return@post
                    status.text = "${entries.size} items loaded"
                    pathLabel.text = path
                    upButton.isEnabled = path != "."

                    if (entries.isEmpty()) {
                        content.addView(makeLabel("यह folder खाली है।", 14f, Color.LTGRAY))
                    }

                    entries.forEach { entry ->
                        val isDirectory = entry.type == "directory"
                        val itemButton = TextView(this).apply {
                            text = (if (isDirectory) "📁  " else "📄  ") + entry.name +
                                if (isDirectory) "  ›" else ""
                            textSize = 14f
                            setTextColor(Color.WHITE)
                            setPadding(dp(12), dp(13), dp(8), dp(13))
                            setBackgroundColor(Color.rgb(27, 29, 39))
                            isClickable = true
                            isFocusable = true
                            setOnClickListener {
                                if (isDirectory) {
                                    loadDirectory(entry.path)
                                } else {
                                    loadFile(entry.path)
                                }
                            }
                        }
                        val params = LinearLayout.LayoutParams(
                            LinearLayout.LayoutParams.MATCH_PARENT,
                            LinearLayout.LayoutParams.WRAP_CONTENT
                        )
                        params.bottomMargin = dp(5)
                        content.addView(itemButton, params)
                    }
                }
            } catch (error: Exception) {
                mainHandler.post {
                    if (generation != requestGeneration || isFinishing) return@post
                    status.text = "ERROR: ${error.message ?: "Backend connection failed"}"
                }
            }
        }
    }

    private fun loadFile(path: String) {
        val generation = ++requestGeneration
        showingFile = true
        status.text = "Reading file..."
        pathLabel.text = path
        content.removeAllViews()
        upButton.isEnabled = true

        executor.execute {
            try {
                val file = makeClient().getCodingRoomFile(path)
                mainHandler.post {
                    if (generation != requestGeneration || isFinishing) return@post
                    status.text = "READ ONLY  •  ${file.size} bytes"
                    content.removeAllViews()

                    val back = makeButton("BACK TO PROJECT FILES") {
                        loadDirectory(currentPath)
                    }
                    content.addView(back)

                    val code = TextView(this).apply {
                        text = file.content
                        textSize = 12f
                        typeface = Typeface.MONOSPACE
                        setTextColor(Color.rgb(220, 225, 235))
                        setTextIsSelectable(true)
                        setPadding(dp(10), dp(12), dp(10), dp(20))
                        setBackgroundColor(Color.rgb(17, 19, 27))
                    }
                    content.addView(code)
                }
            } catch (error: Exception) {
                mainHandler.post {
                    if (generation != requestGeneration || isFinishing) return@post
                    status.text = "ERROR: ${error.message ?: "File read failed"}"
                }
            }
        }
    }

    private fun navigateUp() {
        if (showingFile) {
            loadDirectory(currentPath)
            return
        }
        if (currentPath == ".") return
        val parent = currentPath.substringBeforeLast('/', ".").ifBlank { "." }
        loadDirectory(parent)
    }

    @Deprecated("Deprecated in Android API")
    override fun onBackPressed() {
        if (showingFile) {
            loadDirectory(currentPath)
        } else if (currentPath != ".") {
            navigateUp()
        } else {
            super.onBackPressed()
        }
    }

    override fun onDestroy() {
        requestGeneration++
        executor.shutdownNow()
        super.onDestroy()
    }
}
