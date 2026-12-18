$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Speech
$mic = New-Object System.Speech.Recognition.SpeechRecognitionEngine
$mic.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))
$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer
$speaker.SetOutputToDefaultAudioDevice()
function Send-MessageLine([string]$Text) {
    [Console]::Out.WriteLine([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Text)))
    [Console]::Out.Flush()
}
$mic.SetInputToDefaultAudioDevice()
$mic.SetInputToNull()
Send-MessageLine 'READY'
try {
    while ($null -ne ($line = [Console]::In.ReadLine())) {
        if ($line -eq 'LISTEN' -or $line -eq 'WAKE') {
            $mic.SetInputToDefaultAudioDevice()
            try {
                if ($line -eq 'LISTEN') { [System.Media.SystemSounds]::Asterisk.Play() }
                $heard = $mic.Recognize([TimeSpan]::FromSeconds(7))
            } finally { $mic.SetInputToNull() }
            if ($null -ne $heard) { Send-MessageLine $heard.Text } else { Send-MessageLine '' }
        } elseif ($line.StartsWith('SAY ')) {
            $plain = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($line.Substring(4)))
            $speaker.Speak($plain)
            Send-MessageLine 'OK'
        } else { break }
    }
} finally { $mic.Dispose(); $speaker.Dispose() }
