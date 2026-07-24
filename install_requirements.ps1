$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "Updating pip..."
python -m pip install --upgrade pip

Write-Host "Removing OpenCV packages that can conflict with cv2.face..."
python -m pip uninstall -y opencv-python opencv-python-headless opencv-contrib-python-headless 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "No conflicting OpenCV packages needed removal."
}

Write-Host "Installing laptop assistant requirements..."
python -m pip install --upgrade --force-reinstall "opencv-contrib-python>=4.10.0.84"
python -m pip install --upgrade pyttsx3 SpeechRecognition PyAudio

Write-Host "Checking microphone and facial-recognition support..."
python -c "import cv2, speech_recognition; assert hasattr(cv2, 'face') and hasattr(cv2.face, 'LBPHFaceRecognizer_create'), 'This OpenCV build does not include cv2.face'; print('Installation complete. OpenCV', cv2.__version__, 'includes LBPH facial recognition.')"

if ($LASTEXITCODE -ne 0) {
    throw "Dependency verification failed."
}

Write-Host ""
Write-Host "You can now run: python desktop_assistant.py"
