#!/usr/bin/env python3
"""Prepare a mobile edition from the original SoundDeckVR Android source."""
from pathlib import Path
import re
import sys

if len(sys.argv) != 2:
    raise SystemExit("Usage: prepare_mobile.py <extracted-project-root>")

project = Path(sys.argv[1]).resolve()
app_dir = project / "app"
if not (app_dir / "src/main").is_dir():
    raise SystemExit(f"Android app source not found under {app_dir}")

java_root = app_dir / "src/main/java/com/sounddeck/vr"
mobile_root = app_dir / "src/main/java/com/sounddeck/mobile"
if java_root.exists():
    mobile_root.mkdir(parents=True, exist_ok=True)
    for source_file in java_root.glob("*.kt"):
        content = source_file.read_text(encoding="utf-8")
        content = content.replace("package com.sounddeck.vr", "package com.sounddeck.mobile")
        (mobile_root / source_file.name).write_text(content, encoding="utf-8")
        source_file.unlink()
    try:
        java_root.rmdir()
        java_root.parent.rmdir()
        java_root.parent.parent.rmdir()
    except OSError:
        pass

main_file = mobile_root / "MainActivity.kt"
pcm_file = mobile_root / "PcmAudioStreamer.kt"
if not main_file.exists() or not pcm_file.exists():
    raise SystemExit("Expected SoundDeck Kotlin source files were not found")

source = main_file.read_text(encoding="utf-8")
source = source.replace("import kotlinx.coroutines.cancel", "import kotlinx.coroutines.cancel\nimport kotlinx.coroutines.async\nimport kotlinx.coroutines.coroutineScope")
source = source.replace("private var globalVolume = 0.85f", "@Volatile private var globalVolume = 4.0f\n@Volatile private var outputVolume = 0.85f\n@Volatile private var loopEnabled = false")
start = source.index("    private fun buildInterface() {")
end = source.index("    private fun renderPads() {", start)

mobile_ui = r'''    private fun buildInterface() {
        val compact = resources.configuration.screenWidthDp < 600
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(if (compact) 14 else 22), dp(12), dp(if (compact) 14 else 22), dp(12))
            setBackgroundColor(Color.rgb(8, 13, 25))
        }

        val brand = TextView(this).apply {
            text = "SOUNDDECK  /  MOBILE"
            setTextColor(Color.rgb(236, 244, 255))
            textSize = if (compact) 20f else 22f
            typeface = Typeface.create("sans-serif", Typeface.BOLD)
            gravity = Gravity.CENTER_VERTICAL
        }
        root.addView(brand, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(36)))

        val sub = TextView(this).apply {
            text = "Touch soundboard  •  Android virtual microphone"
            setTextColor(Color.rgb(132, 153, 178))
            textSize = 12f
            setPadding(0, 0, 0, dp(8))
        }
        root.addView(sub)

        val boardRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        boardSpinner = Spinner(this).apply {
            background = rounded("#172337", 12)
            setPadding(dp(8), 0, dp(8), 0)
        }
        boardRow.addView(boardSpinner, LinearLayout.LayoutParams(0, dp(44), 1f))
        boardRow.addView(
            makeButton("＋ BOARD", "#245C61") { createBoard() },
            LinearLayout.LayoutParams(dp(if (compact) 104 else 118), dp(44)).apply { leftMargin = dp(8) }
        )
        root.addView(boardRow, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
            bottomMargin = dp(10)
        })

        val micRow = LinearLayout(this).apply {
            orientation = if (compact) LinearLayout.VERTICAL else LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(12), dp(8), dp(10), dp(8))
            background = rounded("#142236", 14)
        }
        micStatusLabel = TextView(this).apply {
            text = "VIRTUAL MIC  /  NOT CONNECTED"
            setTextColor(Color.rgb(255, 190, 120))
            textSize = 11f
            typeface = Typeface.DEFAULT_BOLD
            gravity = Gravity.CENTER_VERTICAL
        }
        micRow.addView(
            micStatusLabel,
            if (compact) LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(34))
            else LinearLayout.LayoutParams(0, dp(42), 1f)
        )
        micConnectButton = makeButton("CONNECT WIRELESS MIC", "#286D68") {
            if (virtualMicHandle != null) disconnectMicrophone() else showConnectInstructions()
        }
        micRow.addView(
            micConnectButton,
            LinearLayout.LayoutParams(
                if (compact) ViewGroup.LayoutParams.MATCH_PARENT else dp(220),
                dp(42)
            ).apply { if (compact) topMargin = dp(6) }
        )
        root.addView(micRow, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
            bottomMargin = dp(10)
        })

        searchBox = EditText(this).apply {
            hint = "Search sounds…"
            setSingleLine(true)
            textSize = 15f
            setTextColor(Color.WHITE)
            setHintTextColor(Color.rgb(110, 128, 151))
            background = rounded("#121E30", 12)
            setPadding(dp(14), 0, dp(14), 0)
            setOnEditorActionListener { _, _, _ ->
                searchText = text.toString().trim()
                renderPads()
                false
            }
            addTextChangedListener(SimpleTextWatcher { value ->
                searchText = value
                renderPads()
            })
        }

        favoriteButton = makeButton("☆ FAVORITES", "#29364A") {
            favoritesOnly = !favoritesOnly
            updateFavoriteButton()
            renderPads()
        }
        val stopButton = makeButton("STOP ALL", "#883C4C") { stopAll() }
        lateinit var loopButton: Button
        loopButton = makeButton("LOOP OFF", "#34445D") {
            loopEnabled = !loopEnabled
            loopButton.text = if (loopEnabled) "LOOP ON" else "LOOP OFF"
        }

        if (compact) {
            root.addView(searchBox, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(46)).apply {
                bottomMargin = dp(8)
            })
            val actionRow = LinearLayout(this).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
            }
            actionRow.addView(favoriteButton, LinearLayout.LayoutParams(0, dp(44), 1f))
            actionRow.addView(loopButton, LinearLayout.LayoutParams(0, dp(44), 1f).apply { leftMargin = dp(6) })
            actionRow.addView(stopButton, LinearLayout.LayoutParams(0, dp(44), 1f).apply { leftMargin = dp(6) })
            root.addView(actionRow, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = dp(4)
            })
        } else {
            val controlRow = LinearLayout(this).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
            }
            controlRow.addView(searchBox, LinearLayout.LayoutParams(0, dp(46), 1f))
            controlRow.addView(favoriteButton, LinearLayout.LayoutParams(dp(145), dp(46)).apply { leftMargin = dp(8) })
            controlRow.addView(loopButton, LinearLayout.LayoutParams(dp(112), dp(46)).apply { leftMargin = dp(8) })
            controlRow.addView(stopButton, LinearLayout.LayoutParams(dp(118), dp(46)).apply { leftMargin = dp(8) })
            root.addView(controlRow, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = dp(4)
            })
        }

        val section = TextView(this).apply {
            text = "SOUND PADS"
            setTextColor(Color.rgb(132, 153, 178))
            textSize = 12f
            typeface = Typeface.DEFAULT_BOLD
            letterSpacing = 0.12f
            setPadding(dp(2), dp(8), 0, dp(5))
        }
        root.addView(section)

        val scroll = ScrollView(this).apply {
            isFillViewport = true
            overScrollMode = View.OVER_SCROLL_IF_CONTENT_SCROLLS
        }
        val padContainer = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        grid = GridLayout(this).apply {
            columnCount = if (compact) 2 else 4
            useDefaultMargins = false
            alignmentMode = GridLayout.ALIGN_BOUNDS
        }
        padContainer.addView(grid, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        emptyLabel = TextView(this).apply {
            text = "No sounds yet. Tap Add Sound to import an audio file, or record a new one."
            textSize = 14f
            gravity = Gravity.CENTER
            setTextColor(Color.rgb(132, 153, 178))
            setPadding(dp(20), dp(30), dp(20), dp(30))
            visibility = View.GONE
        }
        padContainer.addView(emptyLabel)
        scroll.addView(padContainer)
        root.addView(scroll, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))

        volumeLabel = TextView(this).apply {
            text = "MASTER  850 / 1000"
            setTextColor(Color.rgb(177, 193, 211))
            textSize = 11f
            gravity = Gravity.CENTER_VERTICAL
            typeface = Typeface.DEFAULT_BOLD
            setPadding(dp(8), 0, dp(8), 0)
        }
        volumeBar = SeekBar(this).apply {
            max = 1000
            progress = 850
            progressTintList = android.content.res.ColorStateList.valueOf(Color.rgb(98, 230, 197))
            thumbTintList = android.content.res.ColorStateList.valueOf(Color.rgb(98, 230, 197))
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(seekBar: SeekBar?, progress: Int, fromUser: Boolean) {
                    // Keep the 4x PCM boost active, and change every currently
                    // playing AudioTrack immediately. This affects audio already in flight,
                    // not just the next PCM buffer written by the streamer.
                    globalVolume = 4.0f
                    outputVolume = progress / 1000f
                    activeTracks.toList().forEach { track ->
                        try { track.setVolume(outputVolume) } catch (_: Exception) { }
                    }
                    volumeLabel.text = "MASTER  " + progress + " / 1000  •  LIVE VOLUME • UP TO 4X BOOST"
                }
                override fun onStartTrackingTouch(seekBar: SeekBar?) {}
                override fun onStopTrackingTouch(seekBar: SeekBar?) {}
            })
        }
        recordButton = makeButton("● RECORD", "#713D56") { toggleRecording() }

        val bottom = LinearLayout(this).apply {
            orientation = if (compact) LinearLayout.VERTICAL else LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(8), 0, 0)
        }
        if (compact) {
            val buttonRow = LinearLayout(this).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
            }
            buttonRow.addView(
                makeButton("＋ ADD SOUND", "#286D68") { showAddMenu() },
                LinearLayout.LayoutParams(0, dp(46), 1f)
            )
            buttonRow.addView(recordButton, LinearLayout.LayoutParams(0, dp(46), 1f).apply { leftMargin = dp(8) })
            bottom.addView(buttonRow, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
            val volumeRow = LinearLayout(this).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
            }
            volumeRow.addView(volumeLabel)
            volumeRow.addView(volumeBar, LinearLayout.LayoutParams(0, dp(44), 1f))
            bottom.addView(volumeRow, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        } else {
            bottom.addView(makeButton("＋ ADD SOUND", "#286D68") { showAddMenu() }, LinearLayout.LayoutParams(dp(150), dp(48)))
            bottom.addView(recordButton, LinearLayout.LayoutParams(dp(135), dp(48)).apply { leftMargin = dp(8) })
            bottom.addView(volumeLabel)
            bottom.addView(volumeBar, LinearLayout.LayoutParams(0, dp(44), 1f))
        }
        root.addView(bottom)

        setContentView(root)
        refreshBoardSpinner()
    }

'''

source = source[:start] + mobile_ui + source[end:]
source = source.replace("sounddeck-vr-wireless-debugging", "sounddeck-mobile-wireless-debugging")
source = source.replace("SoundDeck VR microphone", "SoundDeck Mobile microphone")
source = source.replace("SoundDeck VR", "SoundDeck Mobile")
source = source.replace("sounddeck_vr_preferences", "sounddeck_mobile_preferences")
source = source.replace("Connect the wireless microphone before playing sounds", "Connect the Android virtual microphone before playing sounds")
source = source.replace("Developer Mode is enabled for your Android device.", "Developer Options are enabled on your Android phone or tablet.")
source = source.replace("Make sure Developer Mode is enabled for your Android device.", "Make sure Developer Options are enabled on your Android phone or tablet.")
source = source.replace("Tap Pair device with pairing code.", "Tap Pair device with pairing code in Wireless Debugging.")
source = source.replace("Connect Android device microphone", "Connect Android microphone")
source = source.replace("Quest microphone", "Android microphone")
source = source.replace("1. Make sure Developer Mode is enabled for your Quest.", "1. Make sure Developer Options are enabled on your Android phone or tablet.")
source = source.replace("Only approve this on your own headset. VirtuMic audio routing is experimental on Quest and may not be accepted by every game or voice-chat app.", "Only approve this on your own Android device. VirtuMic audio routing is experimental on Android and may not be accepted by every voice-chat app.")
source = source.replace("Quest/game routing is not yet verified.", "Discord and Roblox voice-chat routing are not verified on this device yet.")
source = source.replace("every Quest game selects the virtual input.", "Discord, Roblox, or another voice-chat app selects the virtual input.")
source = source.replace("Open Quest Settings and find Developer Options manually", "Open Android Settings and find Developer Options manually")
source = source.replace("Quest", "Android device")
source = source.replace("This headset reports API", "This device reports API")
source = source.replace("Only approve this on your own headset.", "Only approve this on your own Android device.")
source = source.replace("Quest/game routing is not yet verified.", "Discord and Roblox routing are not verified on this device yet.")
source = source.replace(
    "Quest/game routing is not yet verified",
    "Discord and Roblox voice-chat routing are not yet verified"
)
source = source.replace(
    "It does not guarantee that every Quest game selects the virtual input.",
    "It does not guarantee that Discord, Roblox, or another voice-chat app selects the virtual input."
)
source = source.replace(
    "every Quest game or voice-chat app",
    "every Android voice-chat app"
)
source = source.replace(
    'height = dp(122)',
    'height = dp(if (resources.configuration.screenWidthDp < 600) 116 else 122)'
)
source = source.replace(
    'setMargins(dp(5), dp(5), dp(5), dp(5))',
    'setMargins(dp(4), dp(4), dp(4), dp(4))'
)
mobile_playback = r'''    private fun createSpeakerPlaybackTrack(): AudioTrack {
        val sampleRate = 48_000
        val minimumBuffer = AudioTrack.getMinBufferSize(
            sampleRate,
            AudioFormat.CHANNEL_OUT_MONO,
            AudioFormat.ENCODING_PCM_16BIT
        )
        if (minimumBuffer <= 0) {
            throw IllegalStateException("Android could not create a speaker audio buffer: " + minimumBuffer)
        }
        val attributes = android.media.AudioAttributes.Builder()
            .setUsage(android.media.AudioAttributes.USAGE_MEDIA)
            .setContentType(android.media.AudioAttributes.CONTENT_TYPE_SONIFICATION)
            .build()
        val format = AudioFormat.Builder()
            .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
            .setSampleRate(sampleRate)
            .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
            .build()
        return AudioTrack.Builder()
            .setAudioAttributes(attributes)
            .setAudioFormat(format)
            .setBufferSizeInBytes(maxOf(minimumBuffer * 2, 16 * 1024))
            .setTransferMode(AudioTrack.MODE_STREAM)
            .build()
    }

    private fun playPad(pad: SoundPad) {
        val file = File(filesDir, "sounds/" + pad.fileName)
        if (!file.isFile || file.length() <= 0L) {
            toast("Sound file is missing or empty")
            return
        }

        // Local speaker playback must work even when the virtual microphone is
        // not connected. When it is connected, mirror the same clip to both routes.
        val handle = virtualMicHandle
        val job = appScope.launch {
            var speakerTrack: AudioTrack? = null
            var microphoneTrack: AudioTrack? = null
            try {
                val localTrack = withContext(Dispatchers.IO) { createSpeakerPlaybackTrack() }
                speakerTrack = localTrack
                activeTracks.add(localTrack)
                localTrack.setVolume(outputVolume)
                localTrack.play()

                if (handle != null) {
                    microphoneTrack = try {
                        withContext(Dispatchers.IO) { handle.createManualTrack() }
                    } catch (error: Exception) {
                        toast("Playing on this device; microphone route failed: " + (error.message ?: "unknown error"))
                        null
                    }
                    microphoneTrack?.let { track ->
                        activeTracks.add(track)
                        track.setVolume(outputVolume)
                        track.play()
                    }
                    if (microphoneTrack == null) {
                        toast("Playing on this device. Reconnect the virtual microphone to send sounds to voice chat.")
                    }
                }

                do {
                    coroutineScope {
                        val speakerPlayback = async(Dispatchers.IO) {
                            PcmAudioStreamer.stream(file, localTrack) { globalVolume }
                        }
                        val microphonePlayback = microphoneTrack?.let { track ->
                            async(Dispatchers.IO) {
                                PcmAudioStreamer.stream(file, track) { globalVolume }
                            }
                        }
                        speakerPlayback.await()
                        microphonePlayback?.await()
                    }
                } while (loopEnabled)
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                toast("Sound playback failed: " + (error.message ?: "unknown error"))
            } finally {
                listOfNotNull(speakerTrack, microphoneTrack).forEach { activeTrack ->
                    activeTracks.remove(activeTrack)
                    withContext(Dispatchers.IO) {
                        try {
                            if (activeTrack.playState == AudioTrack.PLAYSTATE_PLAYING) activeTrack.stop()
                        } catch (_: Exception) { }
                        try { activeTrack.flush() } catch (_: Exception) { }
                        try { activeTrack.release() } catch (_: Exception) { }
                    }
                }
            }
        }
        playbackJobs.add(job)
        job.invokeOnCompletion { appScope.launch { playbackJobs.remove(job) } }
    }

'''
play_start = source.index("    private fun playPad(pad: SoundPad) {")
play_end = source.index("    private fun stopAll(", play_start)
source = source[:play_start] + mobile_playback + source[play_end:]

main_file.write_text(source, encoding="utf-8")

pcm = pcm_file.read_text(encoding="utf-8").replace("package com.sounddeck.vr", "package com.sounddeck.mobile")
pcm = pcm.replace(
    "suspend fun stream(file: File, track: AudioTrack, volume: Float)",
    "suspend fun stream(file: File, track: AudioTrack, volume: () -> Float)"
)
pcm = pcm.replace(
    "        track: AudioTrack,\n        volume: Float\n    ) {\n        val rate =",
    "        track: AudioTrack,\n        volume: () -> Float\n    ) {\n        val rate ="
)
pcm = pcm.replace(
    "volume = volume.coerceIn(0f, 1f)",
    "volume = volume().coerceIn(0f, 4f)"
)
pcm = pcm.replace(
    "convertToTargetPcm(bytes, rate, channels, encoding, volume)",
    "convertToTargetPcm(bytes, rate, channels, encoding, volume().coerceIn(0f, 4f))"
)
if "suspend fun stream(file: File, track: AudioTrack, volume: () -> Float)" not in pcm:
    raise SystemExit("Could not update PCM stream volume provider")
if "volume: () -> Float" not in pcm:
    raise SystemExit("Could not update raw PCM volume provider")
if "volume = volume().coerceIn(0f, 4f)" not in pcm:
    raise SystemExit("Could not update decoded audio gain")
if "encoding, volume().coerceIn(0f, 4f)" not in pcm:
    raise SystemExit("Could not update raw audio gain")
pcm_file.write_text(pcm, encoding="utf-8")

gradle_file = app_dir / "build.gradle.kts"
gradle = gradle_file.read_text(encoding="utf-8")
gradle = gradle.replace("compileSdk = 37", "compileSdk = 37")
gradle = gradle.replace('namespace = "com.sounddeck.vr"', 'namespace = "com.sounddeck.mobile"')
gradle = gradle.replace('applicationId = "com.sounddeck.vr"', 'applicationId = "com.sounddeck.mobile"')
gradle = gradle.replace("versionCode = 4", "versionCode = 1")
gradle = gradle.replace('versionName = "1.2.1"', 'versionName = "1.0.0"')
gradle_file.write_text(gradle, encoding="utf-8")

manifest_file = app_dir / "src/main/AndroidManifest.xml"
manifest = manifest_file.read_text(encoding="utf-8")
manifest = manifest.replace('android:label="SoundDeck VR"', 'android:label="SoundDeck Mobile"')
manifest = re.sub(
    r'        <activity\b.*?</activity>',
    '''    <activity
            android:name=".MainActivity"
            android:exported="true"
            android:resizeableActivity="true"
            android:screenOrientation="portrait">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>''',
    manifest,
    flags=re.DOTALL
)
manifest = manifest.replace('android:targetPackage="com.sounddeck.vr"', 'android:targetPackage="com.sounddeck.mobile"')
manifest_file.write_text(manifest, encoding="utf-8")

settings_file = project / "settings.gradle.kts"
settings = settings_file.read_text(encoding="utf-8").replace('rootProject.name = "SoundDeckVR"', 'rootProject.name = "SoundDeckMobile"')
settings_file.write_text(settings, encoding="utf-8")

(project / "README.md").write_text("""# SoundDeck Mobile

Phone-first Android edition of SoundDeck, maintained separately from the original SoundDeckVR project.

## Included
- Touch-friendly portrait layout with two-column sound pads on phones.
- Multiple soundboards.
- Import Android-supported audio files.
- Record sound clips using the device microphone.
- Rename, favorite, recolor, search, and delete sound pads.
- Master volume and Stop All.
- VirtuMic manual PCM injection pipeline for an Android virtual microphone.

## Virtual microphone setup and limitations
The virtual microphone path uses Android Wireless Debugging / ADB pairing and the VirtuMic, ADBeesh, and Shellom libraries to request audio-routing privileges without root. Android 13 (API 33) or newer is required by this integration.

A successful pairing or engine startup does **not** prove that Discord, Roblox, or every other app will select the virtual microphone. Actual voice-chat routing must be tested on each device and app version. This feature is experimental; the app must report connection status honestly.

Only approve Wireless Debugging sessions initiated by your own SoundDeck Mobile app on your own device. The app does not root the device.

## Build
Open the Actions tab and run Build SoundDeck Mobile APK. The workflow produces SoundDeckMobile.apk as a downloadable artifact. This is a debug APK for sideload testing, not a Play Store release.

- Package: com.sounddeck.mobile
- Minimum Android: 13 / API 33
- Compile SDK: 37
- Java: 17
""", encoding="utf-8")

print("Mobile source prepared in", project)
print("App ID: com.sounddeck.mobile")
