$ErrorActionPreference = "Stop"

Add-Type -AssemblyName System.Speech
$outputDirectory = Join-Path $PSScriptRoot "audio"
New-Item -ItemType Directory -Force -Path $outputDirectory | Out-Null
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer

try {
    $voice = $synth.GetInstalledVoices() |
        Where-Object { $_.VoiceInfo.Name -eq "Microsoft David Desktop" } |
        Select-Object -First 1
    if (-not $voice) {
        $voice = $synth.GetInstalledVoices() | Select-Object -First 1
    }
    if (-not $voice) {
        throw "No Windows Speech voice is installed."
    }
    $synth.SelectVoice($voice.VoiceInfo.Name)
    $synth.Rate = -2
    $synth.Volume = 90

    $lines = @(
        @{ File = "narration_01.wav"; Text = "Once, our world knew peace." },
        @{ File = "narration_02.wav"; Text = "Then the heavens broke open." },
        @{ File = "narration_03.wav"; Text = "Our armies fell. Our cities burned." },
        @{ File = "narration_04.wav"; Text = "Beneath the ruins, an ancient eye remembered." },
        @{ File = "narration_05.wav"; Text = "At last, they chose to wake what time had buried." }
    )

    foreach ($line in $lines) {
        $path = Join-Path $outputDirectory $line.File
        $synth.SetOutputToWaveFile($path)
        $synth.Speak($line.Text)
        $synth.SetOutputToNull()
    }
}
finally {
    $synth.Dispose()
}

Write-Output "Generated five narration clips in $outputDirectory"
