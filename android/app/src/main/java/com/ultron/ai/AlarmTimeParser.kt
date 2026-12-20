package com.ultron.ai

object AlarmTimeParser {
    fun parse(text: String): Pair<Int, Int>? {
        val hindiDigits = "०१२३४५६७८९"
        val normalized = buildString {
            for (char in text) {
                val digit = hindiDigits.indexOf(char)
                append(if (digit >= 0) digit.toString() else char)
            }
        }
        val lower = normalized.lowercase()

        val matches = Regex(
            """(?<![\d:])(\d{1,2})(?::(\d{2}))?\s*(am|pm)?(?![:\d])"""
        ).findAll(lower).toList()

        if (matches.size != 1) return null

        val match = matches.single()
        var hour = match.groupValues[1].toIntOrNull() ?: return null
        val minute = match.groupValues[2].takeIf { it.isNotEmpty() }
            ?.toIntOrNull() ?: 0
        val meridiem = match.groupValues[3]

        if (hour !in 0..23 || minute !in 0..59) return null

        val morning = listOf("सुबह", "सवेरे", "प्रातः", "morning")
            .any { lower.contains(it) }
        val afternoon = listOf("दोपहर", "afternoon")
            .any { lower.contains(it) }
        val evening = listOf("शाम", "evening")
            .any { lower.contains(it) }
        val night = listOf("रात", "night")
            .any { lower.contains(it) }

        if ((morning && (afternoon || evening || night)) ||
            (afternoon && (evening || night))) return null

        if (meridiem.isNotEmpty()) {
            if (hour !in 1..12) return null
            if (meridiem == "am" && (afternoon || evening || night)) return null
            if (meridiem == "pm" && morning) return null

            if (meridiem == "am" && hour == 12) hour = 0
            if (meridiem == "pm" && hour in 1..11) hour += 12
        } else {
            when {
                morning -> {
                    if (hour !in 1..12) return null
                    if (hour == 12) hour = 0
                }
                afternoon -> {
                    if (hour !in 1..12) return null
                    if (hour in 1..11) hour += 12
                }
                evening -> {
                    if (hour !in 1..11) return null
                    hour += 12
                }
                night -> {
                    if (hour !in 1..12 && hour !in 13..23) return null
                    if (hour == 12) hour = 0
                    else if (hour in 1..11) hour += 12
                }
                hour == 12 && match.groupValues[2].isNotEmpty() -> Unit
                hour in 1..12 -> return null
            }
        }

        return hour to minute
    }
}
