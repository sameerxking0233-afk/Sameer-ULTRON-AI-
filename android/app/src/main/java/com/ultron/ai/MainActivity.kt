package com.ultron.ai

import android.app.Activity
import android.os.Bundle
import android.content.pm.ActivityInfo
import android.graphics.*
import android.view.View
import kotlin.math.*

class MainActivity : Activity() {
    companion object {
        @Volatile var isUltronSpeaking: Boolean = false
            private set

        fun setUltronSpeaking(speaking: Boolean) {
            isUltronSpeaking = speaking
        }
    }

    private var dashboard: UltronDashboard? = null

    fun setActiveAgent(agentId: String) {
        dashboard?.setActiveAgent(agentId)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE
        window.statusBarColor = Color.BLACK
        window.navigationBarColor = Color.BLACK
        window.decorView.systemUiVisibility =
            View.SYSTEM_UI_FLAG_FULLSCREEN or
            View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or
            View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
        val root = android.widget.FrameLayout(this)
        root.setBackgroundColor(Color.BLACK)

        val dashboardView = UltronDashboard(this)
        dashboard = dashboardView
        root.addView(
            dashboardView,
            android.widget.FrameLayout.LayoutParams(
                android.widget.FrameLayout.LayoutParams.MATCH_PARENT,
                android.widget.FrameLayout.LayoutParams.MATCH_PARENT
            )
        )

        setContentView(root)

        android.os.Handler(android.os.Looper.getMainLooper()).postDelayed({
            if (!isFinishing) {
                root.addView(
                    UltronChatPanel(this),
                    android.widget.FrameLayout.LayoutParams(
                        android.widget.FrameLayout.LayoutParams.MATCH_PARENT,
                        android.widget.FrameLayout.LayoutParams.MATCH_PARENT
                    )
                )
            }
        }, 7000L)
    }
}

class UltronDashboard(context: android.content.Context) : View(context) {
    private val p = Paint(Paint.ANTI_ALIAS_FLAG)
    private val red = Color.rgb(255, 25, 35)
    private val white = Color.rgb(240, 240, 245)
    private val dark = Color.rgb(5, 6, 10)
    private val accent: Int
        get() = if (activeAgentId == "doom") Color.rgb(57, 255, 90) else red
    private fun accentColor(alpha: Int): Int = Color.argb(
        alpha, Color.red(accent), Color.green(accent), Color.blue(accent)
    )

    private var activeAgentId = "ultron"
    private var robotBitmap: Bitmap? =
        BitmapFactory.decodeResource(resources, R.drawable.ultron_agent)

    fun setActiveAgent(agentId: String) {
        val drawableId = when (agentId.lowercase()) {
            "ultron" -> R.drawable.ultron_agent
            "venom" -> R.drawable.venom_agent
            "thor" -> R.drawable.thor_agent
            "sunday" -> R.drawable.sunday_agent
            "jarvis" -> R.drawable.jarvis_agent
            "doom" -> R.drawable.doom_agent
            else -> return
        }

        if (activeAgentId == agentId.lowercase()) return

        val newBitmap = BitmapFactory.decodeResource(resources, drawableId)
            ?: return

        robotBitmap = newBitmap
        activeAgentId = agentId.lowercase()
        invalidate()
    }

    private fun text(c: Canvas, value: String, x: Float, y: Float,
                     size: Float, color: Int, bold: Boolean = false) {
        p.shader = null
        p.style = Paint.Style.FILL
        p.color = color
        p.textSize = size
        p.typeface = Typeface.create(
            "sans-serif", if (bold) Typeface.BOLD else Typeface.NORMAL
        )
        c.drawText(value, x, y, p)
    }

    private val entryStartedAt = System.currentTimeMillis()

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val t = System.currentTimeMillis() / 1000f
        val pulse = (sin(t * 2.2f) + 1f) / 2f
        val scale = min(width / 1600f, height / 900f)
        val save = canvas.save()

        canvas.scale(scale, scale)
        canvas.translate(
            (width / scale - 1600f) / 2f,
            (height / scale - 900f) / 2f
        )
        val entryMs = System.currentTimeMillis() - entryStartedAt
        if (entryMs < 7000L) {
            val progress = (entryMs / 7000f).coerceIn(0f, 1f)
            val eyeProgress = ((entryMs - 1200L) / 1000f).coerceIn(0f, 1f)
            val faceProgress = ((entryMs - 2200L) / 3000f).coerceIn(0f, 1f)
            val pulse = (sin(t * 5f) + 1f) / 2f

            canvas.drawColor(Color.BLACK)

            // Phase 1 and 2: only two red eyes in darkness
            if (entryMs >= 1200L) {
                val eyeY = 357f
                val eyeOffset = 80f
                val eyeRadius = 42f + pulse * 10f

                for (x in listOf(800f - eyeOffset, 800f + eyeOffset)) {
                    p.shader = RadialGradient(
                        x, eyeY, eyeRadius * 2.2f,
                        intArrayOf(
                            Color.argb((180 * eyeProgress).toInt(), 255, 15, 20),
                            Color.argb((100 * eyeProgress).toInt(), 255, 0, 0),
                            Color.TRANSPARENT
                        ), null, Shader.TileMode.CLAMP
                    )
                    p.style = Paint.Style.FILL
                    canvas.drawCircle(x, eyeY, eyeRadius * 2.2f, p)
                    p.shader = null
                    p.color = Color.argb((255 * eyeProgress).toInt(), 255, 25, 30)
                    canvas.drawCircle(x, eyeY, 5f + pulse * 3f, p)
                    p.color = Color.argb((255 * eyeProgress).toInt(), 255, 210, 190)
                    canvas.drawCircle(x, eyeY, 2.5f, p)
                }
            }

            // Phase 3: robot face slowly emerges
            val bitmap = robotBitmap
            if (bitmap != null && faceProgress > 0f) {
                val reveal = faceProgress * faceProgress * (3f - 2f * faceProgress)
                val breathing = 1f + sin(t * 1.3f) * 0.022f
                val tilt = sin(t * 0.8f) * 1.8f
                val moveX = sin(t * 0.9f) * 5f
                val moveY = sin(t * 1.4f) * 8f
                val w = 590f * breathing
                val h = w * bitmap.height / bitmap.width
                val faceSave = canvas.save()
                canvas.translate(moveX, moveY)
                canvas.rotate(tilt, 800f, 440f)
                canvas.scale(breathing, breathing, 800f, 440f)

                p.shader = null
                p.style = Paint.Style.FILL
                p.alpha = (reveal * 255).toInt()
                p.isFilterBitmap = true
                canvas.drawBitmap(
                    bitmap, null,
                    RectF(800f-w/2f, 440f-h/2f, 800f+w/2f, 440f+h/2f), p
                )
                p.alpha = 255
                canvas.restoreToCount(faceSave)

                // Eye glow remains visible over the revealed face
                val eyeY = 440f - h * 0.15f
                val eyeOffset = w * 0.135f
                for (x in listOf(800f-eyeOffset, 800f+eyeOffset)) {
                    p.shader = RadialGradient(
                        x, eyeY, 55f + pulse * 12f,
                        intArrayOf(
                            Color.argb((100 + pulse * 100).toInt(), 255, 10, 15),
                            Color.argb(65, 255, 0, 0),
                            Color.TRANSPARENT
                        ), null, Shader.TileMode.CLAMP
                    )
                    p.style = Paint.Style.FILL
                    canvas.drawCircle(x, eyeY, 55f + pulse * 12f, p)
                    p.shader = null
                }

                // Scanning beam appears as the face emerges
                p.style = Paint.Style.FILL
                p.color = Color.argb((150 * reveal).toInt(), 255, 20, 30)
                val scanY = 170f + ((entryMs % 1800L) / 1800f) * 520f
                canvas.drawRect(490f, scanY, 1110f, scanY + 2.5f, p)

                p.style = Paint.Style.STROKE
                p.strokeWidth = 2f
                p.color = Color.argb((120 * reveal).toInt(), 255, 25, 35)
                canvas.drawCircle(800f, 440f, 300f + pulse * 8f, p)
            }

            p.shader = null
            p.style = Paint.Style.FILL
            if (entryMs >= 2200L) {
                text(canvas, "ULTRON SYSTEM ACTIVATING", 525f, 790f, 24f, red, true)
                text(canvas, "NEURAL CORE  •  POWERING ON", 565f, 830f, 17f, white)
                text(canvas, "PLEASE WAIT", 730f, 870f, 15f, red, true)
            } else if (entryMs >= 1200L) {
                text(canvas, "OPTICAL SYSTEM BOOTING", 610f, 790f, 20f, red, true)
            }

            canvas.restoreToCount(save)
            postInvalidateDelayed(33)
            return
        }
        canvas.drawColor(dark)

        // Futuristic background rings
        p.shader = null
        p.style = Paint.Style.STROKE
        p.strokeWidth = 1.5f
        p.color = accentColor(35)
        for (r in listOf(310f, 335f, 360f)) {
            canvas.drawCircle(800f, 440f, r, p)
        }

        canvas.save()
        canvas.rotate((t * 12f) % 360f, 800f, 440f)
        p.color = accentColor(130)
        p.strokeWidth = 3f
        canvas.drawArc(RectF(440f, 80f, 1160f, 800f), 10f, 45f, false, p)
        canvas.drawArc(RectF(440f, 80f, 1160f, 800f), 190f, 45f, false, p)
        canvas.restore()

        // Red glow behind the original robot image
        p.style = Paint.Style.FILL
        p.shader = RadialGradient(
            800f, 440f, 370f,
            intArrayOf(
                accentColor((35 + pulse * 35).toInt()),
                if (activeAgentId == "doom") Color.argb(35, 0, 90, 25) else Color.argb(35, 180, 0, 10),
                Color.TRANSPARENT
            ),
            null, Shader.TileMode.CLAMP
        )
        canvas.drawCircle(800f, 440f, 370f, p)
        p.shader = null

        // Original ULTRON image, keeping its natural proportions
        val bitmap = robotBitmap
        if (bitmap != null) {
            val maxW = 590f
            val maxH = 650f
            val factor = min(maxW / bitmap.width, maxH / bitmap.height)
            val drawW = bitmap.width * factor
            val drawH = bitmap.height * factor
            val left = 800f - drawW / 2f
            val top = 440f - drawH / 2f

            p.style = Paint.Style.FILL
            p.isFilterBitmap = true
            canvas.drawBitmap(
                bitmap,
                null,
                RectF(left, top, left + drawW, top + drawH),
                p
            )

            if (MainActivity.isUltronSpeaking) {

                            val mouthPulse = (sin(t * 24f) + 1f) / 2f

                            // Normalized mouth positions relative to each agent image.
                            val mouthSpec = when (activeAgentId) {
                                "ultron" -> floatArrayOf(0.50f, 0.535f, 0.18f, 0.012f)
                                "venom"  -> floatArrayOf(0.50f, 0.610f, 0.13f, 0.009f)
                                "thor"   -> floatArrayOf(0.50f, 0.590f, 0.15f, 0.010f)
                                "sunday" -> floatArrayOf(0.60f, 0.455f, 0.13f, 0.013f)
                                "jarvis" -> floatArrayOf(0.50f, 0.575f, 0.18f, 0.010f)
                                else     -> floatArrayOf(0.50f, 0.625f, 0.18f, 0.012f)
                            }

                            val mouthCenterX = left + drawW * mouthSpec[0]
                            val mouthCenterY = top + drawH * mouthSpec[1]
                            val mouthWidth = drawW * mouthSpec[2]
                            val mouthHeight = drawH * (0.004f + mouthSpec[3] * mouthPulse)

                            p.shader = null
                            p.style = Paint.Style.FILL
                            p.color = Color.argb(145, 5, 4, 7)
                            canvas.drawOval(
                                RectF(
                                    mouthCenterX - mouthWidth / 2f,
                                    mouthCenterY - mouthHeight / 2f,
                                    mouthCenterX + mouthWidth / 2f,
                                    mouthCenterY + mouthHeight / 2f
                                ), p
                            )

                            p.style = Paint.Style.STROKE
                            p.strokeWidth = 1.3f
                            p.color = Color.argb(150, 190, 195, 205)
                            canvas.drawArc(
                                RectF(
                                    mouthCenterX - mouthWidth / 2f,
                                    mouthCenterY - mouthHeight,
                                    mouthCenterX + mouthWidth / 2f,
                                    mouthCenterY + mouthHeight,
                                ),
                                8f, 164f, false, p
                            )
                        }

            p.style = Paint.Style.STROKE
            p.strokeWidth = 2.5f
            p.color = accentColor((100 + pulse * 100).toInt())
            canvas.drawRoundRect(
                RectF(left - 8f, top - 8f, left + drawW + 8f, top + drawH + 8f),
                18f, 18f, p
            )
        }

        // Interface labels
        p.style = Paint.Style.FILL
        text(canvas, activeAgentId.uppercase(), 55f, 85f, 36f, white, true)
        text(canvas, "ARTIFICIAL INTELLIGENCE", 58f, 112f, 15f, Color.rgb(145, 145, 155))
        text(canvas, "SYSTEM ONLINE", 58f, 145f, 14f, accent, true)

        text(canvas, "NEURAL CORE ACTIVE", 1230f, 100f, 17f, accent, true)
        text(canvas, "FACIAL INTERFACE", 1230f, 132f, 14f, white)
        text(canvas, "VOICE SYSTEM READY", 1230f, 164f, 14f, Color.rgb(145, 145, 155))

        text(canvas, "I AM ${activeAgentId.uppercase()}", 700f, 845f, 25f, accent, true)
        text(canvas, "LISTENING  •  THINKING  •  RESPONDING",
            560f, 875f, 15f, Color.rgb(160, 150, 155))


        canvas.restoreToCount(save)
        postInvalidateDelayed(33)
    }
}
