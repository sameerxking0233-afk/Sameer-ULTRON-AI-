package com.ultron.ai

import android.app.Activity
import android.os.Bundle
import android.content.pm.ActivityInfo
import android.graphics.*
import android.view.View
import kotlin.math.*

class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE
        window.statusBarColor = Color.BLACK
        window.navigationBarColor = Color.BLACK
        window.decorView.systemUiVisibility =
            View.SYSTEM_UI_FLAG_FULLSCREEN or
            View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or
            View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
        setContentView(UltronDashboard(this))
    }
}

class UltronDashboard(context: android.content.Context) : View(context) {
    private val p = Paint(Paint.ANTI_ALIAS_FLAG)
    private val red = Color.rgb(255, 25, 35)
    private val white = Color.rgb(240, 240, 245)
    private val dark = Color.rgb(5, 6, 10)

    private val robotBitmap by lazy {
        BitmapFactory.decodeResource(resources, R.drawable.ultron_face)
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
        if (entryMs < 6000L) {
            val progress = (entryMs / 6000f).coerceIn(0f, 1f)
            val reveal = ((progress - 0.18f) / 0.55f).coerceIn(0f, 1f)
            val glow = (sin(t * 5f) + 1f) / 2f
            canvas.drawColor(Color.BLACK)
            p.shader = null
            p.style = Paint.Style.STROKE
            p.strokeWidth = 4f
            p.color = Color.argb((100 + glow * 130).toInt(), 255, 20, 30)
            val radius = 90f + progress * 310f
            canvas.drawCircle(800f, 440f, radius, p)
            canvas.save()
            canvas.rotate(t * 65f, 800f, 440f)
            canvas.drawArc(RectF(800f-radius, 440f-radius, 800f+radius, 440f+radius), 15f, 75f, false, p)
            canvas.drawArc(RectF(800f-radius, 440f-radius, 800f+radius, 440f+radius), 195f, 75f, false, p)
            canvas.restore()
            val bitmap = robotBitmap
            if (bitmap != null && reveal > 0f) {
                val w = 590f * (0.82f + reveal * 0.18f)
                val h = w * bitmap.height / bitmap.width
                p.style = Paint.Style.FILL
                p.alpha = (reveal * 255).toInt()
                p.isFilterBitmap = true
                canvas.drawBitmap(bitmap, null, RectF(800f-w/2f, 440f-h/2f, 800f+w/2f, 440f+h/2f), p)
                p.alpha = 255
            }
            p.shader = null
            p.style = Paint.Style.FILL
            p.color = Color.argb(180, 255, 20, 30)
            val scanY = 150f + ((entryMs % 1800L) / 1800f) * 600f
            canvas.drawRect(480f, scanY, 1120f, scanY + 3f, p)
            text(canvas, "ULTRON SYSTEM INITIALIZING", 525f, 790f, 24f, red, true)
            text(canvas, "NEURAL CORE  •  POWERING ON", 565f, 830f, 17f, white)
            text(canvas, "PLEASE WAIT", 730f, 870f, 15f, red, true)
            canvas.restoreToCount(save)
            postInvalidateDelayed(33)
            return
        }

        canvas.drawColor(dark)

        // Futuristic background rings
        p.shader = null
        p.style = Paint.Style.STROKE
        p.strokeWidth = 1.5f
        p.color = Color.argb(35, 255, 30, 40)
        for (r in listOf(310f, 335f, 360f)) {
            canvas.drawCircle(800f, 440f, r, p)
        }

        canvas.save()
        canvas.rotate((t * 12f) % 360f, 800f, 440f)
        p.color = Color.argb(130, 255, 25, 35)
        p.strokeWidth = 3f
        canvas.drawArc(RectF(440f, 80f, 1160f, 800f), 10f, 45f, false, p)
        canvas.drawArc(RectF(440f, 80f, 1160f, 800f), 190f, 45f, false, p)
        canvas.restore()

        // Red glow behind the original robot image
        p.style = Paint.Style.FILL
        p.shader = RadialGradient(
            800f, 440f, 370f,
            intArrayOf(
                Color.argb((35 + pulse * 35).toInt(), 255, 0, 15),
                Color.argb(35, 180, 0, 10),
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

            p.style = Paint.Style.STROKE
            p.strokeWidth = 2.5f
            p.color = Color.argb((100 + pulse * 100).toInt(), 255, 25, 35)
            canvas.drawRoundRect(
                RectF(left - 8f, top - 8f, left + drawW + 8f, top + drawH + 8f),
                18f, 18f, p
            )
        }

        // Interface labels
        p.style = Paint.Style.FILL
        text(canvas, "ULTRON", 55f, 85f, 36f, white, true)
        text(canvas, "ARTIFICIAL INTELLIGENCE", 58f, 112f, 15f, Color.rgb(145, 145, 155))
        text(canvas, "SYSTEM ONLINE", 58f, 145f, 14f, red, true)

        text(canvas, "NEURAL CORE ACTIVE", 1230f, 100f, 17f, red, true)
        text(canvas, "FACIAL INTERFACE", 1230f, 132f, 14f, white)
        text(canvas, "VOICE SYSTEM READY", 1230f, 164f, 14f, Color.rgb(145, 145, 155))

        text(canvas, "I AM ULTRON", 700f, 845f, 25f, red, true)
        text(canvas, "LISTENING  •  THINKING  •  RESPONDING",
            560f, 875f, 15f, Color.rgb(160, 150, 155))


        canvas.restoreToCount(save)
        postInvalidateDelayed(33)
    }
}
