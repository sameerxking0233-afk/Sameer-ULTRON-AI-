package com.ultron.ai

import org.json.JSONObject
import org.json.JSONArray
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

data class UltronAgent(
    val id: String,
    val name: String,
    val role: String
)

data class UltronIntent(
    val matched: Boolean,
    val action: String = "",
    val target: String = "",
    val needsConfirmation: Boolean = false,
    val label: String = ""
)


data class AgnesVideoResult(
    val videoId: String,
    val status: String,
    val progress: Double,
    val videoUrl: String? = null,
    val error: String? = null
)

data class CodingRoomEntry(
    val name: String,
    val path: String,
    val type: String,
    val size: Long?
)

data class CodingRoomFile(
    val path: String,
    val size: Long,
    val content: String,
    val readOnly: Boolean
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

    fun getCodingRoomTree(
        path: String = ".",
        limit: Int = 100,
        offset: Int = 0
    ): List<CodingRoomEntry> {
        if (path.isBlank()) throw IOException("Folder path खाली है")
        if (limit !in 1..200 || offset !in 0..100000) {
            throw IOException("Coding Room pagination invalid है")
        }

        val encodedPath = URLEncoder.encode(path, "UTF-8")
        val result = request(
            "/api/coding-room/tree?path=$encodedPath&limit=$limit&offset=$offset"
        )
        val entries = result.optJSONArray("entries")
            ?: throw IOException("Project Explorer response अधूरा है")

        return buildList {
            for (index in 0 until entries.length()) {
                val item = entries.optJSONObject(index) ?: continue
                val name = item.optString("name").takeIf { it.isNotBlank() }
                    ?: continue
                val itemPath = item.optString("path").takeIf { it.isNotBlank() }
                    ?: continue
                val type = item.optString("type").takeIf { it.isNotBlank() }
                    ?: continue
                val size = if (item.isNull("size")) null else item.optLong("size")

                add(CodingRoomEntry(name, itemPath, type, size))
            }
        }
    }

    fun getCodingRoomFile(path: String): CodingRoomFile {
        if (path.isBlank()) throw IOException("File path खाली है")

        val encodedPath = URLEncoder.encode(path, "UTF-8")
        val result = request("/api/coding-room/file?path=$encodedPath")
        val filePath = result.optString("path")
        val content = result.optString("content")

        if (filePath.isBlank() || !result.has("content")) {
            throw IOException("Code Viewer response अधूरा है")
        }

        return CodingRoomFile(
            path = filePath,
            size = result.optLong("size"),
            content = content,
            readOnly = result.optBoolean("read_only", true)
        )
    }

    fun parseIntent(text: String): UltronIntent {
        if (text.isBlank()) throw IOException("कमांड खाली है")

        val body = JSONObject().put("text", text)
        val result = request("/api/intent", "POST", body)

        return UltronIntent(
            matched = result.optBoolean("matched", false),
            action = result.optString("action"),
            target = result.optString("target"),
            needsConfirmation = result.optBoolean("needs_confirmation", false),
            label = result.optString("label")
        )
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
            val hasId3Header = audio.size >= 3 &&
                audio[0] == 'I'.code.toByte() &&
                audio[1] == 'D'.code.toByte() &&
                audio[2] == '3'.code.toByte()

            val hasMpegFrameSync = audio.size >= 2 &&
                (audio[0].toInt() and 0xFF) == 0xFF &&
                (audio[1].toInt() and 0xE0) == 0xE0

            if (!hasId3Header && !hasMpegFrameSync) {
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

    fun createAgnesTextVideo(
        prompt: String,
        seconds: String,
        size: String,
        aspectRatio: String
    ): AgnesVideoResult {
        if (prompt.isBlank()) throw IOException("वीडियो prompt खाली है")

        val body = JSONObject().apply {
            put("prompt", prompt.trim())
            put("mode", "text")
            put("seconds", seconds)
            put("size", size)
            put("aspect_ratio", aspectRatio)
        }

        val result = request("/api/agnes/video/create", "POST", body)
        val id = result.optString("video_id").trim()
        if (id.isBlank()) throw IOException("Agnes ने Video ID नहीं दी")

        return AgnesVideoResult(
            videoId = id,
            status = result.optString("status", "queued"),
            progress = result.optDouble("progress", 0.0)
        )
    }

    fun getAgnesVideoStatus(videoId: String): AgnesVideoResult {
        if (videoId.isBlank()) throw IOException("Video ID खाली है")

        val encodedId = URLEncoder.encode(videoId.trim(), "UTF-8")
        val result = request(
            "/api/agnes/video/status?video_id=$encodedId"
        )

        val id = result.optString("video_id").trim()
        val state = result.optString("status").trim()
        if (id.isBlank() || state.isBlank()) {
            throw IOException("Agnes status response अधूरा है")
        }

        val url = if (
            result.has("video_url") && !result.isNull("video_url")
        ) result.optString("video_url").takeIf { it.isNotBlank() } else null

        val error = if (
            result.has("error") && !result.isNull("error")
        ) result.optString("error").takeIf { it.isNotBlank() } else null

        return AgnesVideoResult(
            videoId = id,
            status = state,
            progress = result.optDouble("progress", 0.0),
            videoUrl = url,
            error = error
        )
    }

}
