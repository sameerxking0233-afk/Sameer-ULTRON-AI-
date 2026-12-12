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

    private fun metal(c: Canvas, path: Path, top: Int, middle: Int, bottom: Int) {
        p.shader = LinearGradient(
            0f, 170f, 0f, 780f,
            intArrayOf(top, middle, bottom),
            floatArrayOf(0f, 0.48f, 1f),
            Shader.TileMode.CLAMP
        )
        p.style = Paint.Style.FILL
        c.drawPath(path, p)
        p.shader = null
        p.style = Paint.Style.STROKE
        p.strokeWidth = 3f
        p.color = Color.argb(150, 190, 190, 205)
        c.drawPath(path, p)
        p.style = Paint.Style.FILL
    }

    private fun glow(c: Canvas, x: Float, y: Float, radius: Float, alpha: Int) {
        p.shader = RadialGradient(
            x, y, radius,
            intArrayOf(
                Color.argb(alpha, 255, 20, 25),
                Color.argb(alpha / 2, 255, 0, 0),
                Color.TRANSPARENT
            ),
            null, Shader.TileMode.CLAMP
        )
        c.drawCircle(x, y, radius, p)
        p.shader = null
    }

    private fun face(c: Canvas, t: Float) {
        val cx = 800f
        val cy = 445f
        val pulse = (sin(t * 2.2f) + 1f) / 2f
        val blinkCycle = (t % 5.2f)
        val blink = when {
            blinkCycle < 0.16f -> 1f - blinkCycle / 0.16f
            blinkCycle < 0.25f -> (blinkCycle - 0.16f) / 0.09f
            else -> 1f
        }.coerceIn(0f, 1f)
        val gaze = sin(t * 0.65f) * 5f

        // Outer head armor
        val helmet = Path().apply {
            moveTo(cx, cy - 295f)
            lineTo(cx + 205f, cy - 235f)
            lineTo(cx + 265f, cy - 75f)
            lineTo(cx + 235f, cy + 155f)
            lineTo(cx + 155f, cy + 275f)
            lineTo(cx, cy + 310f)
            lineTo(cx - 155f, cy + 275f)
            lineTo(cx - 235f, cy + 155f)
            lineTo(cx - 265f, cy - 75f)
            lineTo(cx - 205f, cy - 235f)
            close()
        }
        metal(c, helmet,
            Color.rgb(235, 235, 240),
            Color.rgb(65, 70, 82),
            Color.rgb(12, 14, 21))

        // Top forehead armor
        val forehead = Path().apply {
            moveTo(cx - 145f, cy - 235f)
            lineTo(cx, cy - 280f)
            lineTo(cx + 145f, cy - 235f)
            lineTo(cx + 105f, cy - 110f)
            lineTo(cx, cy - 145f)
            lineTo(cx - 105f, cy - 110f)
            close()
        }
        metal(c, forehead,
            Color.rgb(245, 245, 250),
            Color.rgb(105, 110, 125),
            Color.rgb(25, 27, 35))

        // Central forehead red power line
        glow(c, cx, cy - 205f, 48f, (90 + pulse * 90).toInt())
        p.color = red
        p.strokeWidth = 4f
        c.drawLine(cx, cy - 245f, cx, cy - 165f, p)

        // Dark face plate
        val mask = Path().apply {
            moveTo(cx - 185f, cy - 100f)
            lineTo(cx - 125f, cy - 150f)
            lineTo(cx + 125f, cy - 150f)
            lineTo(cx + 185f, cy - 100f)
            lineTo(cx + 150f, cy + 155f)
            lineTo(cx + 75f, cy + 245f)
            lineTo(cx, cy + 270f)
            lineTo(cx - 75f, cy + 245f)
            lineTo(cx - 150f, cy + 155f)
            close()
        }
        metal(c, mask,
            Color.rgb(100, 105, 118),
            Color.rgb(23, 26, 35),
            Color.rgb(3, 4, 8))

        // Side cheek armor
        for (side in listOf(-1f, 1f)) {
            val cheek = Path().apply {
                moveTo(cx + side * 155f, cy - 90f)
                lineTo(cx + side * 205f, cy - 35f)
                lineTo(cx + side * 170f, cy + 145f)
                lineTo(cx + side * 105f, cy + 190f)
                lineTo(cx + side * 125f, cy + 30f)
                close()
            }
            metal(c, cheek,
                Color.rgb(205, 205, 215),
                Color.rgb(75, 78, 90),
                Color.rgb(15, 17, 24))

            p.color = red
            p.strokeWidth = 4f
            c.drawLine(cx + side * 175f, cy - 5f,
                cx + side * 145f, cy + 100f, p)
        }

        // Eye sockets and red eye glow
        for (side in listOf(-1f, 1f)) {
            val ex = cx + side * 85f + gaze
            val ey = cy - 48f

            glow(c, ex, ey, 105f, (110 + pulse * 100).toInt())

            val eye = Path().apply {
                moveTo(ex - 59f, ey - 12f)
                lineTo(ex + 62f, ey - 30f)
                lineTo(ex + 40f, ey + 17f)
                lineTo(ex - 28f, ey + 24f)
                close()
            }

            c.save()
            c.clipRect(ex - 75f, ey - 45f,
                ex + 75f, ey + 45f)
            p.shader = LinearGradient(
                ex, ey - 25f, ex, ey + 25f,
                intArrayOf(Color.WHITE, red, Color.rgb(95, 0, 0)),
                null, Shader.TileMode.CLAMP
            )
            c.drawPath(eye, p)
            p.shader = null

            // Eyelid animation
            if (blink < 0.98f) {
                p.shader = LinearGradient(
                    ex, ey - 40f, ex, ey + 30f,
                    Color.rgb(65, 68, 78),
                    Color.rgb(8, 9, 14),
                    Shader.TileMode.CLAMP
                )
                c.drawRect(
                    ex - 78f, ey - 50f,
                    ex + 78f, ey - 50f + (1f - blink) * 100f,
                    p
                )
                p.shader = null
            }
            c.restore()
        }

        // Nose bridge
        val nose = Path().apply {
            moveTo(cx - 24f, cy + 5f)
            lineTo(cx, cy + 65f)
            lineTo(cx + 24f, cy + 5f)
            lineTo(cx + 17f, cy + 90f)
            lineTo(cx - 17f, cy + 90f)
            close()
        }
        metal(c, nose,
            Color.rgb(180, 185, 195),
            Color.rgb(50, 55, 65),
            Color.rgb(10, 12, 18))

        // Mechanical jaw
        val jaw = Path().apply {
            moveTo(cx - 115f, cy + 135f)
            lineTo(cx - 65f, cy + 220f)
            lineTo(cx, cy + 245f)
            lineTo(cx + 65f, cy + 220f)
            lineTo(cx + 115f, cy + 135f)
            lineTo(cx + 85f, cy + 250f)
            lineTo(cx, cy + 290f)
            lineTo(cx - 85f, cy + 250f)
            close()
        }
        metal(c, jaw,
            Color.rgb(180, 185, 195),
            Color.rgb(65, 68, 78),
            Color.rgb(12, 14, 20))

        // Animated mouth
        val mouthOpen = 5f + pulse * 17f
        glow(c, cx, cy + 175f, 65f, (60 + pulse * 100).toInt())
        p.color = Color.rgb(2, 2, 5)
        c.drawRoundRect(
            cx - 48f, cy + 163f,
            cx + 48f, cy + 163f + mouthOpen,
            8f, 8f, p
        )
        p.color = red
        p.strokeWidth = 3f
        c.drawLine(cx - 35f, cy + 160f,
            cx + 35f, cy + 160f, p)

        // Jaw vents
        for (side in listOf(-1f, 1f)) {
            for (i in 0..2) {
                p.color = Color.rgb(130, 135, 145)
                c.drawRoundRect(
                    cx + side * 80f - 12f,
                    cy + 195f + i * 13f,
                    cx + side * 80f + 12f,
                    cy + 200f + i * 13f,
                    3f, 3f, p
                )
            }
        }
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val t = System.currentTimeMillis() / 1000f
        val scale = min(width / 1600f, height / 900f)
        val save = canvas.save()
        canvas.scale(scale, scale)
        canvas.translate(
            (width / scale - 1600f) / 2f,
            (height / scale - 900f) / 2f
        )

        canvas.drawColor(dark)

        // Subtle futuristic background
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
        canvas.drawArc(
            RectF(440f, 80f, 1160f, 800f),
            10f, 45f, false, p
        )
        canvas.drawArc(
            RectF(440f, 80f, 1160f, 800f),
            190f, 45f, false, p
        )
        canvas.restore()
        p.style = Paint.Style.FILL

        // Robot face
        face(canvas, t)

        text(canvas, "ULTRON", 55f, 85f, 36f, white, true)
        text(canvas, "ARTIFICIAL INTELLIGENCE", 58f, 112f,
            15f, Color.rgb(145, 145, 155))
        text(canvas, "SYSTEM ONLINE", 58f, 145f,
            14f, red, true)

        text(canvas, "NEURAL CORE ACTIVE", 1230f, 100f,
            17f, red, true)
        text(canvas, "FACIAL INTERFACE", 1230f, 132f,
            14f, white)
        text(canvas, "VOICE SYSTEM READY", 1230f, 164f,
            14f, Color.rgb(145, 145, 155))

        text(canvas, "I AM ULTRON", 700f, 845f,
            25f, red, true)
        text(canvas, "LISTENING  •  THINKING  •  RESPONDING",
            560f, 875f, 15f, Color.rgb(160, 150, 155))

        canvas.restoreToCount(save)
        postInvalidateDelayed(33)
    }
}
