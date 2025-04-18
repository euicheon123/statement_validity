#!/usr/bin/env python3
# -*- coding: utf-8 -*-

########################################
# Imports
########################################
import socket
import sounddevice as sd
import numpy as np
from pylsl import StreamInfo, StreamOutlet
from psychopy import visual, core, event

########################################
# Socket Connection
########################################
s = socket.create_connection(("localhost", 22345))

########################################
# PsychoPy Window Setup
########################################
win = visual.Window(
    size=(1440, 900),
    fullscr=False,
    color='#191919',
    units='pix',
    screen=1
)

# Image stimulus
image_stim = visual.ImageStim(
    win=win,
    image='statement_instruction.png',
    size=(1100, 700)
)

# Timer text stimulus
timer_text = visual.TextStim(
    win=win,
    text='00:00',
    pos=(550, 400),        # position below the image, adjust as needed
    color='white',
    height=50
)

# Create a clock to track elapsed time
timer_clock = core.Clock()

########################################
# Beep Generation/Playback
########################################

def generate_sine_beep(
    frequency=440,      # Frequency in Hz
    duration=0.5,       # Duration in seconds
    samplerate=44100,
    amplitude=0.1       # Keep amplitude low to avoid clipping
):
    """Generate a simple sine wave beep."""
    t = np.linspace(0, duration, int(samplerate*duration), endpoint=False)
    waveform = amplitude * np.sin(2 * np.pi * frequency * t)
    return waveform

def play_beep(frequency=440, duration=0.5, device=3):
    """Play a sine wave beep on a specified output device."""
    beep_data = generate_sine_beep(frequency=frequency, duration=duration)
    sd.play(beep_data, samplerate=44100, device=device, blocking=True)

########################################
# LSL Audio Setup
########################################
audio_fs = 44100
n_channels = 1

info = StreamInfo(
    name='AudioStream',
    type='Audio',
    channel_count=n_channels,
    nominal_srate=audio_fs,
    channel_format='float32',
    source_id='AudioLSL_001'
)
outlet = StreamOutlet(info)

audio_stream = None
is_recording = False

def audio_callback(indata, frames, time, status):
    if status:
        print(f"Sounddevice I/O status: {status}")
    # Push microphone data to LSL
    outlet.push_chunk(indata.copy().flatten())

def start_experiment():
    global audio_stream, is_recording
    # Use device index=1 for Anker microphone
    audio_stream = sd.InputStream(
        samplerate=audio_fs,
        channels=n_channels,
        device=1,  # Microphone device index
        callback=audio_callback
    )
    audio_stream.start()
    is_recording = True

def stop_experiment():
    global audio_stream, is_recording
    if audio_stream is not None:
        audio_stream.stop()
        audio_stream.close()
        audio_stream = None
    is_recording = False

########################################
# Main Script
########################################

# 1. Start sending audio to LSL immediately
start_experiment()

show_timer = False

while True:
    # Draw the stimulus
    image_stim.draw()
    
    if show_timer:
        # Get elapsed time as an integer (seconds)
        elapsed_int = int(timer_clock.getTime())
        # Convert to mm:ss
        minutes = elapsed_int // 60
        seconds = elapsed_int % 60
        timer_text.text = f"{minutes:02d}:{seconds:02d}"
        timer_text.draw()
    
    win.flip()

    keys = event.getKeys()

    # Start recording to XDF (and play start beep)
    if 'r' in keys:
        s.sendall(b"select all\n")
        s.sendall(b"filename {root:C:\\Users\\euich\\Desktop\\Code\\xdf\\} {template:test_timer.xdf}\n")
        s.sendall(b"start\n")
        core.wait(2)
        # Play "start" beep
        play_beep(frequency=440, duration=0.5, device=3)
        
        timer_clock.reset()
        show_timer = True

    # Stop recording (and play end beep)
    if 'e' in keys:
        # Play "stop" beep (different frequency to distinguish)
        play_beep(frequency=660, duration=0.5, device=3)
        s.sendall(b"stop\n")
        core.wait(10)
        stop_experiment()  # same as if 'q' was pressed
        break

    # Quit the experiment
    if 'q' in keys:
        stop_experiment()
        break

# Close everything
win.close()
core.quit()

