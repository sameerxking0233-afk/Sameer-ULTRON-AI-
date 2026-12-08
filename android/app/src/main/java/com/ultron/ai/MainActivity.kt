package com.ultron.ai

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

val UltronRed = Color(0xFFFF1744)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme(
                colorScheme = darkColorScheme(
                    primary = UltronRed,
                    background = Color.Black,
                    surface = Color.Black
                )
            ) {
                Surface(modifier = Modifier.fillMaxSize(), color = Color.Black) {
                    HomeScreen()
                }
            }
        }
    }
}

@Composable
fun HomeScreen() {
    val transition = rememberInfiniteTransition(label = "reactor")
    val pulse by transition.animateFloat(
        initialValue = 0.85f,
        targetValue = 1.0f,
        animationSpec = infiniteRepeatable(
            tween(1400, easing = FastOutSlowInEasing),
            RepeatMode.Reverse
        ),
        label = "pulse"
    )
    val angle by transition.animateFloat(
        initialValue = 0f,
        targetValue = 360f,
        animationSpec = infiniteRepeatable(tween(6000, easing = LinearEasing)),
        label = "angle"
    )

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center
    ) {
        Text(
            text = "ULTRON AI",
            color = UltronRed,
            fontSize = 32.sp,
            fontWeight = FontWeight.Bold,
            letterSpacing = 6.sp
        )
        Spacer(Modifier.height(32.dp))
        Canvas(modifier = Modifier.size(220.dp)) {
            val r = size.minDimension / 2f * pulse
            drawCircle(color = UltronRed.copy(alpha = 0.15f), radius = r)
            drawCircle(color = UltronRed, radius = r * 0.9f, style = Stroke(width = 4.dp.toPx()))
            val arcSize = r * 1.4f
            drawArc(
                color = UltronRed,
                startAngle = angle,
                sweepAngle = 90f,
                useCenter = false,
                topLeft = Offset(center.x - arcSize / 2f, center.y - arcSize / 2f),
                size = Size(arcSize, arcSize),
                style = Stroke(width = 8.dp.toPx())
            )
            drawCircle(color = UltronRed, radius = r * 0.15f)
        }
        Spacer(Modifier.height(32.dp))
        Text(text = "SYSTEM ONLINE", color = UltronRed.copy(alpha = 0.8f), fontSize = 14.sp, letterSpacing = 4.sp)
    }
}
