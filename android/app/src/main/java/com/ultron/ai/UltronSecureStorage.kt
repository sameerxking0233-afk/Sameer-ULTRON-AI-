package com.ultron.ai

import android.content.Context
import android.util.Base64
import android.util.Log
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties

class UltronSecureStorage(context: Context) {

    private val prefs = context.applicationContext.getSharedPreferences(
        "ultron_private_settings",
        Context.MODE_PRIVATE
    )

    companion object {
        private const val TAG = "ULTRON_SECURITY"
        private const val KEY_ALIAS = "ultron_app_token_key"
        private const val ENCRYPTED_TOKEN_KEY = "app_token_encrypted"
        private const val LEGACY_TOKEN_KEY = "app_token"
        private const val IV_LENGTH = 12
        private const val TAG_LENGTH = 128
    }

    @Synchronized
    fun getAppToken(): String {
        val encrypted = prefs.getString(ENCRYPTED_TOKEN_KEY, null)

        if (!encrypted.isNullOrBlank()) {
            try {
                val decryptedToken = decrypt(encrypted)
                if (prefs.contains(LEGACY_TOKEN_KEY)) {
                    val removed = prefs.edit().remove(LEGACY_TOKEN_KEY).commit()
                    if (!removed) {
                        Log.w(TAG, "Legacy token cleanup failed after encrypted read.")
                    }
                }
                return decryptedToken
            } catch (e: Exception) {
                Log.e(TAG, "Encrypted token could not be read; checking legacy fallback.", e)
                return prefs.getString(LEGACY_TOKEN_KEY, "").orEmpty()
            }
        }

        val legacyToken = prefs.getString(LEGACY_TOKEN_KEY, "").orEmpty()
        if (legacyToken.isBlank()) return ""

        return try {
            val encryptedToken = encrypt(legacyToken)
            val verifiedToken = decrypt(encryptedToken)

            if (verifiedToken == legacyToken) {
                val migrated = prefs.edit()
                    .putString(ENCRYPTED_TOKEN_KEY, encryptedToken)
                    .commit()

                if (!migrated) {
                    Log.e(TAG, "Encrypted token save failed; legacy token retained.")
                    return legacyToken
                }

                val storedToken = prefs.getString(ENCRYPTED_TOKEN_KEY, null)
                if (storedToken != encryptedToken || decrypt(storedToken.orEmpty()) != legacyToken) {
                    Log.e(TAG, "Encrypted token verification failed; legacy token retained.")
                    return legacyToken
                }

                val removed = prefs.edit()
                    .remove(LEGACY_TOKEN_KEY)
                    .commit()

                if (!removed) {
                    Log.w(TAG, "Legacy token cleanup failed; encrypted token is available.")
                }

                verifiedToken
            } else {
                legacyToken
            }
        } catch (e: Exception) {
            Log.e(TAG, "Token migration failed; legacy token retained.", e)
            legacyToken
        }
    }

    @Synchronized
    fun saveAppToken(token: String): Boolean {
        if (token.isBlank()) return false

        return try {
            val encryptedToken = encrypt(token)
            val verifiedToken = decrypt(encryptedToken)

            if (verifiedToken != token) return false

            val saved = prefs.edit()
                .putString(ENCRYPTED_TOKEN_KEY, encryptedToken)
                .commit()

            if (!saved) {
                Log.e(TAG, "Encrypted token save failed; legacy token retained.")
                return false
            }

            val storedToken = prefs.getString(ENCRYPTED_TOKEN_KEY, null)
            if (storedToken != encryptedToken || decrypt(storedToken.orEmpty()) != token) {
                Log.e(TAG, "Stored encrypted token verification failed; legacy token retained.")
                return false
            }

            val removed = prefs.edit()
                .remove(LEGACY_TOKEN_KEY)
                .commit()

            if (!removed) {
                Log.w(TAG, "Legacy token cleanup failed; verified encrypted token remains available.")
            }

            true
        } catch (e: Exception) {
            Log.e(TAG, "Secure token storage failed.", e)
            false
        }
    }

    fun getTokenFingerprint(): String {
        val token = getAppToken()
        if (token.isBlank()) return "MISSING"
        val digest = java.security.MessageDigest.getInstance("SHA-256")
            .digest(token.toByteArray(Charsets.UTF_8))
        return digest.take(8).joinToString("") { "%02x".format(it) }
    }

    private fun encrypt(value: String): String {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, getOrCreateKey())

        val encrypted = cipher.doFinal(value.toByteArray(Charsets.UTF_8))
        val combined = cipher.iv + encrypted

        return Base64.encodeToString(combined, Base64.NO_WRAP)
    }

    private fun decrypt(value: String): String {
        val combined = Base64.decode(value, Base64.NO_WRAP)
        require(combined.size > IV_LENGTH + TAG_LENGTH / 8) {
            "Invalid encrypted token data."
        }

        val iv = combined.copyOfRange(0, IV_LENGTH)
        val encrypted = combined.copyOfRange(IV_LENGTH, combined.size)

        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(
            Cipher.DECRYPT_MODE,
            getOrCreateKey(),
            GCMParameterSpec(TAG_LENGTH, iv)
        )

        return String(cipher.doFinal(encrypted), Charsets.UTF_8)
    }

    private fun getOrCreateKey(): SecretKey {
        val keyStore = KeyStore.getInstance("AndroidKeyStore").apply {
            load(null)
        }

        val existingKey = keyStore.getKey(KEY_ALIAS, null) as? SecretKey
        if (existingKey != null) return existingKey

        val generator = KeyGenerator.getInstance(
            KeyProperties.KEY_ALGORITHM_AES,
            "AndroidKeyStore"
        )

        generator.init(
            KeyGenParameterSpec.Builder(
                KEY_ALIAS,
                KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
            )
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .setRandomizedEncryptionRequired(true)
                .build()
        )

        return generator.generateKey()
    }
}
