# 🛡️ Silent Alert: Advancing Women's Security AI

A real-time gesture recognition system that detects distress signals through hand gestures and body language, automatically sending SMS alerts to emergency contacts with location data.

## 📋 Table of Contents
- [Features](#features)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Usage](#usage)
- [System Architecture](#system-architecture)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)

## ✨ Features

- **Real-time Hand Detection**: Uses MediaPipe Holistic for accurate hand landmark detection
- **Gesture Recognition**: BiLSTM deep learning model trained to identify rescue and emergency signals
- **Live Video Processing**: Process webcam or uploaded video files in real-time
- **Automatic SMS Alerts**: Send immediate SMS notifications via Twilio when rescue gestures are detected
- **Geolocation Integration**: Captures user's location and includes it in alert messages
- **User-Friendly Interface**: Streamlit-based web interface with intuitive controls
- **Session State Management**: Persistent state management across application reruns

## 📁 Project Structure

```
Silent Alert/
├── App.py                 # Main Streamlit application
├── requirements.txt       # Python dependencies
├── bilstm_model_600.h5    # Pre-trained BiLSTM model (not included)
└── README.md             # This file
```

## 🚀 Installation

### Prerequisites
- Python 3.8+
- macOS, Windows, or Linux
- Webcam or video file for testing
- Twilio account (for SMS alerts)

### Setup Steps

1. **Clone or Download the Project**
   ```bash
   cd "Silent Alert"
   ```

2. **Create Virtual Environment** (Recommended)
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Add the BiLSTM Model**
   - Place `bilstm_model_600.h5` in the project directory
   - This is the pre-trained model for gesture recognition

5. **Configure Twilio Credentials**
   - Update the following in `App.py`:
     ```python
     account_sid = 'YOUR_TWILIO_ACCOUNT_SID'
     auth_token = 'YOUR_TWILIO_AUTH_TOKEN'
     from_='+YOUR_TWILIO_PHONE_NUMBER'
     to='+EMERGENCY_CONTACT_NUMBER'
     ```

## 💻 Usage

### Running the Application
```bash
streamlit run App.py
```

The application will open in your default browser at `http://localhost:8501`

### Using the Application

1. **Enable/Disable Alerts**
   - Click "On" in the Alert Message panel to enable SMS alerts
   - Click "Off" to disable alerts

2. **Allow Geolocation**
   - Grant location permission when prompted
   - Location will be included in alert messages

3. **Option A: Webcam Stream**
   - Click "Start" button to begin real-time webcam processing
   - Click "Stop" to end the session

4. **Option B: Video Upload**
   - Upload an MP4 video file
   - Click "Start" to process the video
   - Click "Stop" to end processing

5. **Monitor Status**
   - Watch the video feed for real-time detection visualization
   - Check status displays for current detection state
   - View alert messages for notification status

## 🏗️ System Architecture

### Data Flow
```
Video Input (Webcam/File)
    ↓
Frame Extraction (OpenCV)
    ↓
Hand Detection (MediaPipe)
    ↓
Landmark Buffering (500 frames)
    ↓
Gesture Classification (BiLSTM Model)
    ↓
Alert Triggering (if Rescue detected)
    ↓
SMS Dispatch (Twilio) + Geolocation
```

### Key Components

#### 1. **MediaPipe Holistic**
- Detects 21 hand landmarks per hand
- Provides x, y, z coordinates for each landmark
- Tracks hand presence across frames

#### 2. **BiLSTM Model**
- Input: 500 frames × 63 landmarks (21 landmarks × 3 coordinates)
- Output: Classification probabilities
  - Rescue: confidence > 0.99999
  - Emergency: confidence > 0.999
  - Not Accurate: lower confidence

#### 3. **Session State Management**
- Maintains application state across Streamlit reruns
- Stores video capture object, landmark buffers, and alert status

#### 4. **Twilio Integration**
- Sends SMS alerts with timestamp
- Includes Google Maps location link
- Tracks alert count

## ⚙️ Configuration

### Model Parameters
Edit these in `App.py` to adjust detection sensitivity:

```python
# MediaPipe Holistic settings
min_detection_confidence=0.5   # Lower = more sensitive
min_tracking_confidence=0.5    # Lower = more sensitive

# Prediction thresholds
rescue_threshold = 0.99999     # Very high confidence
emergency_threshold = 0.999    # High confidence
```

### Landmark Buffering
```python
buffer_size = 500              # Frames to collect before prediction
trigger_pattern = [1, 0, 0, 0] # Hand present, then absent pattern
```

## 🔧 Troubleshooting

### Issue: "Model file not found"
**Solution**: Ensure `bilstm_model_600.h5` is in the project directory

### Issue: Webcam not accessible
**Solution**: 
- Check camera permissions in system settings
- Try restarting the application
- Verify no other app is using the camera

### Issue: SMS alerts not sending
**Solution**:
- Verify Twilio credentials are correct
- Check account balance in Twilio dashboard
- Ensure phone numbers are in correct format (+country_code)

### Issue: Poor hand detection
**Solution**:
- Ensure good lighting conditions
- Keep hand within frame
- Move hand more clearly to improve landmark tracking

### Issue: Model predictions inaccurate
**Solution**:
- Record more training data
- Retrain the BiLSTM model with new samples
- Adjust prediction thresholds

## 📊 Session State Variables

| Variable | Type | Description |
|----------|------|-------------|
| `cap` | VideoCapture | Active video capture object |
| `landmarks_buffer` | list | Buffered hand landmarks |
| `current_status` | str | "Waiting" or "Collecting Landmarks" |
| `alert` | str | "Rescue", "Emergency", "Not Accurate", or "None" |
| `rescue_cnt` | int | Count of rescue signals detected |
| `on_alert_message` | bool | Alert sending enabled/disabled |
| `latitude` | float | User's latitude coordinate |
| `longitude` | float | User's longitude coordinate |

## 📝 Gesture Format

Hand landmarks are captured as:
- **21 landmarks per hand** (standard MediaPipe format)
- **3 coordinates each**: x (horizontal), y (vertical), z (depth)
- **Total features**: 63 values per frame
- **Sequence length**: 500 frames for model input

## 🔐 Security Notes

⚠️ **Important**: 
- Replace hardcoded Twilio credentials with environment variables in production
- Use `.env` file to store sensitive information
- Never commit credentials to version control

### Secure Credential Setup
```python
import os
from dotenv import load_dotenv

load_dotenv()
account_sid = os.getenv('TWILIO_ACCOUNT_SID')
auth_token = os.getenv('TWILIO_AUTH_TOKEN')
```

## 🤝 Contributing

To improve this project:
1. Record additional training data
2. Retrain the BiLSTM model with more samples
3. Test with diverse demographics and hand shapes
4. Submit improvements via pull requests

## 📄 License

This project is developed for safety and security purposes.

## 📧 Support

For issues, questions, or suggestions, please contact the development team.

---

**Made with ❤️ to advance women's security**
