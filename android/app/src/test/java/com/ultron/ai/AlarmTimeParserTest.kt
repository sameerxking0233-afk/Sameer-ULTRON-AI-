package com.ultron.ai

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class AlarmTimeParserTest {

    @Test
    fun parsesValidTimes() {
        val cases = listOf(
            "7:30 AM" to (7 to 30),
            "12 AM" to (0 to 0),
            "12 PM" to (12 to 0),
            "सुबह 6:15" to (6 to 15),
            "7 शाम" to (19 to 0),
            "7 PM रात" to (19 to 0),
            "19:30" to (19 to 30),
            "12:00" to (12 to 0),
            "00:30" to (0 to 30),
            "12 रात" to (0 to 0),
            "12 दोपहर" to (12 to 0),
            "७:३० सुबह" to (7 to 30)
        )

        cases.forEach { (input, expected) ->
            assertEquals("Input: $input", expected, AlarmTimeParser.parse(input))
        }
    }

    @Test
    fun rejectsInvalidOrAmbiguousTimes() {
        val cases = listOf(
            "7:5 PM",
            "25:00",
            "7 AM रात",
            "2 घंटे बाद 7:30 PM",
            "7",
            "12",
            "7:60 PM",
            "12 शाम",
            "सुबह 7 शाम"
        )

        cases.forEach { input ->
            assertNull("Input should be rejected: $input", AlarmTimeParser.parse(input))
        }
    }
}
