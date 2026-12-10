package com.ultron.ai

import android.app.Activity
import android.os.Bundle
import android.content.pm.ActivityInfo
import android.graphics.*
import android.view.*
import android.widget.Toast
import kotlin.math.*

class MainActivity : Activity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE
        window.statusBarColor = Color.rgb(8, 5, 8)
        window.navigationBarColor = Color.rgb(8, 5, 8)
        window.decorView.systemUiVisibility =
            View.SYSTEM_UI_FLAG_FULLSCREEN or
            View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or
            View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY

        setContentView(UltronDashboard(this))
    }
}

class UltronDashboard(context: android.content.Context) : View(context) {

    private val red = Color.rgb(255, 55, 55)
    private val white = Color.rgb(235, 235, 240)
    private val muted = Color.rgb(150, 145, 150)
    private val bg = Color.rgb(8, 7, 10)
    private val p = Paint(Paint.ANTI_ALIAS_FLAG)

    private fun text(c: Canvas, s: String, x: Float, y: Float,
                     size: Float, color: Int = white, bold: Boolean = false) {
        p.color = color
        p.textSize = size
        p.typeface = if (bold) Typeface.create("sans-serif", Typeface.BOLD)
                     else Typeface.create("sans-serif", Typeface.NORMAL)
        p.style = Paint.Style.FILL
        c.drawText(s, x, y, p)
    }

    private fun panel(c: Canvas, x: Float, y: Float, w: Float, h: Float) {
        p.color = Color.argb(185, 17, 15, 19)
        p.style = Paint.Style.FILL
        c.drawRoundRect(x, y, x+w, y+h, 13f, 13f, p)

        p.color = Color.argb(170, 115, 48, 55)
        p.style = Paint.Style.STROKE
        p.strokeWidth = 1.3f
        c.drawRoundRect(x, y, x+w, y+h, 13f, 13f, p)
        p.style = Paint.Style.FILL

        p.color = red
        c.drawRect(x+12, y+13, x+17, y+29, p)
    }

    private fun line(c: Canvas, x: Float, y: Float, w: Float,
                     progress: Float = 1f) {
        p.color = Color.rgb(65, 35, 40)
        c.drawRoundRect(x, y, x+w, y+5, 5f, 5f, p)
        p.color = red
        c.drawRoundRect(x, y, x+w*progress, y+5, 5f, 5f, p)
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)

        val scale = min(width / 1600f, height / 900f)
        val save = canvas.save()
        canvas.scale(scale, scale)
        canvas.translate(
            (width / scale - 1600f) / 2f,
            (height / scale - 900f) / 2f
        )

        val c = canvas
        c.drawColor(bg)

        // Background grid
        p.color = Color.argb(22, 255, 70, 70)
        p.strokeWidth = 1f
        for (x in 0..1600 step 50) c.drawLine(x.toFloat(), 0f, x.toFloat(), 900f, p)
        for (y in 0..900 step 50) c.drawLine(0f, y.toFloat(), 1600f, y.toFloat(), p)

        // Outer frame
        p.color = Color.rgb(105, 40, 48)
        p.style = Paint.Style.STROKE
        p.strokeWidth = 2f
        c.drawRoundRect(10f, 12f, 1590f, 888f, 20f, 20f, p)
        p.style = Paint.Style.FILL

        // Header
        text(c, "ULTRON", 45f, 75f, 43f, white, true)
        text(c, "ARTIFICIAL INTELLIGENCE", 47f, 103f, 17f, muted)
        text(c, "VERSION 7.0", 47f, 126f, 14f, muted)
        line(c, 45f, 145f, 350f)

        // Left status panel
        panel(c, 30f, 165f, 405f, 205f)
        text(c, "SYSTEM STATUS", 55f, 200f, 17f, red, true)

        // Radar
        p.color = red
        p.style = Paint.Style.STROKE
        p.strokeWidth = 2f
        for (r in listOf(22f, 42f, 62f)) c.drawCircle(112f, 272f, r, p)
        c.drawLine(50f, 272f, 174f, 272f, p)
        c.drawLine(112f, 210f, 112f, 334f, p)
        p.style = Paint.Style.FILL
        p.color = white
        c.drawCircle(112f, 272f, 4f, p)

        text(c, "POWER CORE", 215f, 230f, 14f)
        text(c, "100%", 365f, 230f, 14f, white, true)
        text(c, "SYSTEMS", 215f, 265f, 14f)
        text(c, "ONLINE", 350f, 265f, 14f, red, true)
        text(c, "NETWORK", 215f, 300f, 14f)
        text(c, "SECURE", 350f, 300f, 14f)
        text(c, "THREATS", 215f, 335f, 14f)
        text(c, "NONE", 350f, 335f, 14f, red, true)

        // AI capabilities
        panel(c, 30f, 390f, 300f, 260f)
        text(c, "AI CAPABILITIES", 55f, 425f, 18f, white, true)

        val names = listOf("LEARNING", "ADAPTATION", "STRATEGY",
                           "COMPUTING", "TECH CONTROL", "NETWORKING")
        for (i in names.indices) {
            val y = 468f + i * 30f
            text(c, names[i], 55f, y, 13f)
            line(c, 165f, y-12f, 95f, 0.9f)
            text(c, "READY", 270f, y, 11f, red)
        }

        // System log
        panel(c, 30f, 675f, 410f, 195f)
        text(c, "SYSTEM LOG", 55f, 712f, 18f, white, true)
        val logs = listOf(
            "INITIALIZING ULTRON...",
            "SYSTEMS ONLINE",
            "GEMINI CONNECTION READY",
            "VOICE MODULE STANDBY",
            "ALL SYSTEMS CHECKED"
        )
        for (i in logs.indices) {
            text(c, "22:${38+i}:0${i}", 55f, 750f+i*23f, 12f, muted)
            text(c, logs[i], 135f, 750f+i*23f, 12f,
                 if (i == 2) red else white)
        }

        // Central AI Core
        val cx = 800f
        val cy = 425f

        p.style = Paint.Style.STROKE
        for (i in 0..5) {
            p.color = Color.argb(100-i*12, 255, 45, 50)
            p.strokeWidth = if (i == 0) 3f else 1.5f
            c.drawCircle(cx, cy, 145f+i*24f, p)
        }
        p.style = Paint.Style.FILL

        p.shader = RadialGradient(cx, cy, 145f,
            intArrayOf(Color.rgb(100, 15, 20),
                       Color.rgb(35, 12, 18),
                       Color.rgb(8, 7, 10)),
            null, Shader.TileMode.CLAMP)
        c.drawCircle(cx, cy, 140f, p)
        p.shader = null

        // Futuristic core rings
        p.color = red
        p.style = Paint.Style.STROKE
        p.strokeWidth = 5f
        val rect = RectF(cx-125f, cy-125f, cx+125f, cy+125f)
        c.drawArc(rect, -65f, 105f, false, p)
        c.drawArc(rect, 115f, 105f, false, p)
        p.color = Color.rgb(150, 150, 160)
        p.strokeWidth = 3f
        c.drawArc(RectF(cx-105f, cy-105f, cx+105f, cy+105f),
                  195f, 150f, false, p)
        p.style = Paint.Style.FILL

        // Stylized glowing AI face
        p.shader = RadialGradient(cx, cy, 110f,
            intArrayOf(Color.rgb(255, 100, 90),
                       Color.rgb(110, 20, 25),
                       Color.rgb(25, 10, 15)),
            null, Shader.TileMode.CLAMP)
        val face = Path().apply {
            moveTo(cx, cy-100f)
            lineTo(cx+85f, cy-48f)
            lineTo(cx+100f, cy+48f)
            lineTo(cx+45f, cy+100f)
            lineTo(cx-45f, cy+100f)
            lineTo(cx-100f, cy+48f)
            lineTo(cx-85f, cy-48f)
            close()
        }
        c.drawPath(face, p)
        p.shader = null

        // Eyes
        p.color = Color.rgb(255, 245, 240)
        p.setShadowLayer(24f, 0f, 0f, red)
        c.drawOval(cx-78f, cy-42f, cx-23f, cy+2f, p)
        c.drawOval(cx+23f, cy-42f, cx+78f, cy+2f, p)
        p.clearShadowLayer()

        // Mouth
        p.color = red
        c.drawRoundRect(cx-38f, cy+48f, cx+38f, cy+61f, 7f, 7f, p)

        text(c, "ULTRON AI CORE", cx-82f, cy+185f, 18f, red, true)
        text(c, "GEMINI INTELLIGENCE", cx-105f, cy+210f, 13f, muted)

        // Right network panel
        panel(c, 1170f, 100f, 390f, 265f)
        text(c, "GLOBAL NETWORK", 1200f, 145f, 20f, white, true)
        text(c, "CONNECTION STATUS", 1200f, 172f, 13f, muted)
        text(c, "CONNECTED TO ULTRON", 1200f, 215f, 15f, red)
        text(c, "GEMINI AI ENGINE", 1200f, 255f, 15f)
        text(c, "ELEVENLABS VOICE", 1200f, 290f, 15f)
        text(c, "NETWORK MONITOR", 1200f, 330f, 13f, muted)

        // Mission panel
        panel(c, 1200f, 390f, 360f, 245f)
        text(c, "MISSION PROTOCOL", 1230f, 435f, 19f, white, true)
        text(c, "01  ANALYZE", 1230f, 485f, 15f)
        text(c, "02  ADAPT", 1230f, 520f, 15f)
        text(c, "03  IMPROVE", 1230f, 555f, 15f)
        text(c, "04  ASSIST", 1230f, 590f, 15f, red, true)

        // Power gauge
        panel(c, 1200f, 665f, 360f, 205f)
        text(c, "POWER CORE", 1230f, 705f, 19f, white, true)
        p.color = red
        p.style = Paint.Style.STROKE
        p.strokeWidth = 12f
        c.drawArc(RectF(1280f, 720f, 1480f, 920f),
                  135f, 270f, false, p)
        p.style = Paint.Style.FILL
        text(c, "100%", 1340f, 825f, 35f, white, true)
        text(c, "SYSTEM READY", 1340f, 850f, 12f, red)

        // Bottom quote
        text(c, "THERE ARE NO STRINGS ON ME.", 600f, 815f, 19f, red, true)
        text(c, "ONLY CALCULATIONS.", 650f, 842f, 16f, white)
        text(c, "— ULTRON", 740f, 865f, 13f, muted)

        // Footer
        text(c, "ULTRON OS v7.0", 1370f, 875f, 13f, muted)

        canvas.restoreToCount(save)
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        if (event.action == MotionEvent.ACTION_UP) {
            Toast.makeText(context,
                "ULTRON Interface Ready. Voice module coming next.",
                Toast.LENGTH_SHORT).show()
            return true
        }
        return true
    }
}
