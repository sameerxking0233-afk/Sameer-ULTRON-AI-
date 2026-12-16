package com.ultron.ai

import org.json.JSONObject
import org.json.JSONArray
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

data class UltronAgent(
    val id: String,
    val name: String,
    val role: String
)

class UltronApiClient(
    private val baseUrl: String,
    private val token: String
) {
    private fun request(
        path: String,
        method: String = "GET",
        body: JSONObject? = null
    ): JSONObject {
        val cleanUrl = baseUrl.trim().trimEnd('/')
        if (cleanUrl.isBlank()) throw IOException("Backend URL खाली है")
        if (token.isBlank()) throw IOException("App Token सेट नहीं है")

        val connection = (URL("$cleanUrl$path").openConnection() as HttpURLConnection)
        try {
            connection.requestMethod = method
            connection.connectTimeout = 10000
            connection.readTimeout = 60000
            connection.setRequestProperty("Accept", "application/json")
            connection.setRequestProperty("X-Ultron-Token", token)

            if (body != null) {
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                connection.outputStream.use {
                    it.write(body.toString().toByteArray(Charsets.UTF_8))
                }
            }

            val status = connection.responseCode
            val stream = if (status in 200..299) {
                connection.inputStream
            } else {
                connection.errorStream
            }

            val response = stream?.bufferedReader()?.use { it.readText() }.orEmpty()

            if (status !in 200..299) {
                throw IOException("Server error $status: ${response.take(300)}")
            }

            return JSONObject(response)
        } finally {
            connection.disconnect()
        }
    }

    fun getAgents(): List<UltronAgent> {
        val result = request("/api/agents")
        val array: JSONArray = result.optJSONArray("agents")
            ?: throw IOException("Server से AI सूची नहीं मिली")

        val agents = mutableListOf<UltronAgent>()
        for (i in 0 until array.length()) {
            val item = array.getJSONObject(i)
            agents.add(
                UltronAgent(
                    id = item.optString("id"),
                    name = item.optString("name"),
                    role = item.optString("role")
                )
            )
        }
        return agents
    }


    fun synthesize(
        text: String,
        stability: Double = 0.5,
        similarity: Double = 0.75,
        speed: Double = 1.0,
        agentId: String = "ultron"
    ): ByteArray {
        if (text.isBlank()) throw IOException("आवाज़ के लिए टेक्स्ट खाली है")

        val cleanUrl = baseUrl.trim().trimEnd('/')
        if (cleanUrl.isBlank()) throw IOException("Backend URL खाली है")
        if (token.isBlank()) throw IOException("App Token सेट नहीं है")

        val connection = (URL("$cleanUrl/api/tts").openConnection() as HttpURLConnection)
        try {
            connection.requestMethod = "POST"
            connection.connectTimeout = 10000
            connection.readTimeout = 60000
            connection.doOutput = true
            connection.setRequestProperty("Accept", "audio/mpeg")
            connection.setRequestProperty("Content-Type", "application/json; charset=utf-8")
            connection.setRequestProperty("X-Ultron-Token", token)

            val body = JSONObject().apply {
                put("text", text)
                put("agent_id", agentId)
                put("stability", stability)
                put("similarity", similarity)
                put("speed", speed)
            }

            connection.outputStream.use {
                it.write(body.toString().toByteArray(Charsets.UTF_8))
            }

            val status = connection.responseCode
            if (status !in 200..299) {
                val error = connection.errorStream?.bufferedReader()?.use { it.readText() }.orEmpty()
                throw IOException("ElevenLabs error $status: ${error.take(250)}")
            }

            val audio = connection.inputStream.use { it.readBytes() }
            if (audio.size < 3 ||
                audio[0] != 'I'.code.toByte() ||
                audio[1] != 'D'.code.toByte() ||
                audio[2] != '3'.code.toByte()
            ) {
                throw IOException("ElevenLabs से सही MP3 ऑडियो नहीं मिला")
            }
            return audio
        } finally {
            connection.disconnect()
        }
    }

    fun askAgent(
        agentId: String,
        message: String,
        sessionId: String
    ): String {
        val body = JSONObject().apply {
            put("agent_id", agentId)
            put("text", message)
            put("session_id", sessionId)
        }

        val result = request("/api/agents/ask", "POST", body)
        return result.optString("reply").takeIf { it.isNotBlank() }
            ?: throw IOException("AI से खाली जवाब मिला")
    }
}
