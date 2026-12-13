# SoundDeck Mobile

A separate Android/mobile edition of SoundDeck, maintained independently from [SoundDeckVR](https://github.com/kaiblazemoore1-crypto/SoundDeckVR).

## Goal

- A touch-first Android soundboard interface.
- A startup choice for **Mobile** or **VR** mode, with this repository dedicated to **Mobile**.
- Sound playback from user-imported audio clips.
- An optional microphone-routing integration, investigated separately from ordinary speaker playback.
- An independently built APK through GitHub Actions.

## Important audio-routing note

Android does not provide a normal public API that lets an ordinary app replace another app's microphone input. This project must not claim that Discord or Roblox voice chat can hear soundboard audio until microphone routing is implemented and verified on real devices. Any privileged or Shizuku-based mode will be clearly labelled, require the user's explicit setup, and gracefully report when the phone does not support it.

## Build

The GitHub Actions workflow will prepare the existing SoundDeck source as a starting point, then the mobile-specific implementation and APK build workflow will be added here. The original VR repository is not modified by this project.
