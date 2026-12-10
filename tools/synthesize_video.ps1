$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$stage = Join-Path (Split-Path $PSScriptRoot -Parent) 'deliverables\_render'
$scenes = Get-Content -LiteralPath (Join-Path $stage 'narration.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$synth.SelectVoice('Microsoft Irina Desktop')
$synth.Rate = 1
$format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo([System.Speech.AudioFormat.EncodingFormat]::Pcm,22050,16,1,44000,2,$null)
try {
    for ($i = 0; $i -lt $scenes.Count; $i++) {
        $path = Join-Path $stage ('voice{0:d2}.wav' -f $i)
        $synth.SetOutputToWaveFile($path, $format)
        $synth.Speak($scenes[$i].speech)
        $synth.SetOutputToNull()
    }
} finally {
    $synth.Dispose()
}
Write-Output 'Russian narration generated.'
