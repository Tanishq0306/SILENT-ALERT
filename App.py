"""
Silent Alert: Advancing Women's Security AI

A Streamlit-based web application that uses machine learning to detect distress signals
through hand gestures and body language using real-time video processing. When a rescue
signal is detected, the application sends an alert message with location data to a 
designated emergency contact via Twilio SMS.

Author: Silent Alert Team
Version: 1.0
"""

import os
import cv2
import mediapipe as mp
import numpy as np
from tensorflow.keras.models import load_model
import streamlit as st
from twilio.rest import Client
from datetime import datetime
from streamlit_geolocation import streamlit_geolocation
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Initialize timestamp for alert logging
current_timestamp = datetime.now()

# ============================================================================
# MEDIAPIPE INITIALIZATION
# ============================================================================
# Initialize MediaPipe Holistic model for real-time pose and hand detection
# - static_image_mode=False: Process video frames (not static images)
# - min_detection_confidence=0.5: Minimum confidence for hand detection
# - min_tracking_confidence=0.5: Minimum confidence for hand tracking
mp_holistic = mp.solutions.holistic
holistic = mp_holistic.Holistic(
    static_image_mode=False, 
    min_detection_confidence=0.5, 
    min_tracking_confidence=0.5
)

# ============================================================================
# SESSION STATE INITIALIZATION
# ============================================================================
# Initialize BiLSTM model for gesture classification
# The model is trained to detect rescue signals from hand landmarks
if 'model' not in st.session_state:
    st.session_state.model = load_model('bilstm_model_600.h5')

# Initialize session state variables for managing application state across reruns
if 'cap' not in st.session_state:
    st.session_state.cap = None
    """Video capture object for camera or video file"""
if 'landmarks_buffer' not in st.session_state:
    st.session_state.landmarks_buffer = []
    """Buffer to store hand landmark data for gesture analysis"""
if 'current_status' not in st.session_state:
    st.session_state.current_status = "Waiting"
    """Current processing status: 'Waiting' or 'Collecting Landmarks'"""
if 'alert' not in st.session_state:
    st.session_state.alert = "None"
    """Current alert type: 'Rescue', 'Emergency', 'Not Accurate', or 'None'"""
if 'lm_cnt' not in st.session_state:
    st.session_state.lm_cnt = []
    """Landmark detection count: 1 if detected, 0 if not in frame"""
if 'on_alert_message' not in st.session_state:
    st.session_state.on_alert_message = None
    """Flag to enable/disable alert message sending"""
if 'label' not in st.session_state:
    st.session_state.label = None
    """Predicted gesture label"""
if 'alert_msg_sent' not in st.session_state:
    st.session_state.alert_msg_sent = None
    """Status message for the last alert sent"""
if 'rescue_cnt' not in st.session_state:
    st.session_state.rescue_cnt = 0
    """Counter for number of rescue signals detected"""
if 'current_datetime' not in st.session_state:
    st.session_state.current_datetime = None
    """Timestamp of the last alert"""
if 'latitude' not in st.session_state:
    st.session_state.latitude = None
    """User's latitude for geolocation"""
if 'longitude' not in st.session_state:
    st.session_state.longitude = None
    """User's longitude for geolocation"""

# ============================================================================
# GESTURE PREDICTION FUNCTION
# ============================================================================
def predict(padded_landmarks):
    """
    Predict gesture type from hand landmarks using BiLSTM model.
    
    The function:
    1. Loads the pre-trained BiLSTM model
    2. Reshapes input to match model expectations (1, 500, 63)
    3. Makes prediction on the gesture
    4. Updates session state with prediction result
    5. Sends alert if rescue gesture is detected with high confidence
    
    Args:
        padded_landmarks (np.ndarray): Array of hand landmarks padded to 500 frames,
                                       shape: (500, 63) where 63 = 21 landmarks * 3 coords
    
    Returns:
        None: Updates st.session_state with prediction results
    
    Prediction Thresholds:
        - Rescue: confidence > 0.99999
        - Emergency: confidence > 0.999
        - Not Accurate: confidence below both thresholds
    """
    # Load the trained BiLSTM model
    st.session_state.model = load_model('bilstm_model_600.h5')
    input_data = padded_landmarks.reshape(1, 500, 63)
    prediction = st.session_state.model.predict(input_data)
    print(prediction)
    #print(prediction[0][np.argmax(prediction[0])])
    st.session_state.model=False
    if prediction[0][0]> 0.99999:
        #predicted_label = np.argmax(prediction)
        st.session_state.label = 'Rescue'
        st.session_state.rescue_cnt+=1

        if st.session_state.on_alert_message:
            formatted_timestamp = current_timestamp.strftime("%Y-%m-%d %H:%M:%S")
            st.session_state.current_datetime=formatted_timestamp

            sent_success=alert_message_on()
            st.session_state.alert_msg_sent=sent_success
        else:
            
            sent_fail=alert_message_off()
            st.session_state.alert_msg_sent=sent_fail

    elif prediction[0][1]> 0.999:
        st.session_state.label = 'Emergency'
    else:
        st.session_state.label = "Not Accurate"
    
    # Clear buffers after prediction
    st.session_state.landmarks_buffer.clear()
    st.session_state.lm_cnt.clear()

    """
    Process video frames from camera or uploaded video.
    
    This function:
    1. Captures frames from the video source
    2. Detects hand landmarks using MediaPipe Holistic
    3. Buffers landmarks when hands are detected
    4. Makes predictions when sufficient data is collected
    5. Displays real-time status and alerts on the video
    6. Sends emergency alerts when rescue gestures are detected
    
    Args:
        placeholder (streamlit.delta_generator.DeltaGenerator): Container for video display
        info_placeholder (streamlit.delta_generator.DeltaGenerator): Container for status messages
    
    Returns:
        None: Updates placeholders with video frames and status information
    
    Detection Logic:
        - Waits for 10+ frames with hands detected
        - Triggers prediction when 4 consecutive frames show: hand present, then absent (1,0,0,0)
        - Pads landmarks to 500 frames for model input
    """
    
    while st.session_state.cap.isOpened():
        ret, frame = st.session_state.cap.read()
        if not ret:
            st.warning("Try again upload video or camera not accessible.")
            break

        # Convert frame to RGB for MediaPipe
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = holistic.process(frame_rgb)

        if results.right_hand_landmarks is None:
            st.session_state.lm_cnt.append(0)
            st.session_state.current_status = "Waiting"

        if results.right_hand_landmarks:
            frame_landmarks = np.array([[lm.x, lm.y, lm.z] for lm in results.right_hand_landmarks.landmark]).flatten()
            if frame_landmarks is not None:
                st.session_state.landmarks_buffer.append(frame_landmarks)
                st.session_state.lm_cnt.append(1)
                st.session_state.current_status = "Collecting Landmarks"

        if len(st.session_state.lm_cnt) > 10 and sum(st.session_state.lm_cnt) > 10:
            if st.session_state.lm_cnt[-4:] == [1, 0, 0, 0]:
                if len(st.session_state.landmarks_buffer) < 500:
                    padded_landmarks = np.vstack(
                        [st.session_state.landmarks_buffer, np.zeros((500 - len(st.session_state.landmarks_buffer), 63))]
                    )
                else:
                    padded_landmarks = np.array(st.session_state.landmarks_buffer[-500:])
                if padded_landmarks.shape[0] == 500:
                    predict(padded_landmarks)
                    st.session_state.alert = st.session_state.label  # Update Alert with prediction result

        # Draw a box for status display
        frame_height, frame_width, _ = frame.shape
        box_height = 50
        cv2.rectangle(frame, (0, 0), (frame_width, box_height), (255, 255, 255), -1)
        cv2.rectangle(frame, (0, 0), (frame_width, box_height), (0, 0, 0), 2)

        # Display Current Status and Alert
        font_scale = 0.6
        font_thickness = 2
        cv2.putText(frame, "Current Status:", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 0), font_thickness)
        cv2.putText(frame, st.session_state.current_status, (160, 30), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 255), font_thickness)

        cv2.putText(frame, "Alert:", (frame_width // 2 + 50, 30), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 0), font_thickness)
        cv2.putText(frame, st.session_state.alert, (frame_width // 2 + 110, 30), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 255), font_thickness)

        # Display the frame
        placeholder.image(frame, channels="BGR", use_column_width=True)

        info_placeholder.info(st.session_state.alert_msg_sent)

        #if st.session_state.alert == 'Rescue':
            
# ============================================================================
# STREAMLIT UI SETUP
# ============================================================================
st.set_page_config(page_title="Silent Alert", layout="wide")
st.title("🛡️ Silent Alert: Advancing Women's Security AI")
st.markdown("""
    *A real-time gesture recognition system for emergency detection and alert distribution*
""")

# Initialize placeholders for video feed and status information
if 'placeholder' not in st.session_state:
    st.session_state.placeholder = st.empty()

# Initialize placeholder with a default image if not already done
default_image = np.zeros((400, 730, 3), dtype=np.uint8)

if 'info_placeholder' not in st.session_state:
    st.session_state.info_placeholder = st.empty()

if 'placeholder_initialized' not in st.session_state or not st.session_state.placeholder_initialized:
    st.session_state.placeholder.image(default_image, channels="RGB")
    st.session_state.placeholder_initialized = True

if 'info_placeholder_intialized' not in st.session_state or not st.session_state.info_placeholder_intialized:
    st.session_state.info_placeholder.info(st.session_state.alert_msg_sent)
    st.session_state.info_placeholder_intialized=True

def start_camera():
    """
    Initialize and start video capture from the default camera (camera index 0).
    
    Creates a cv2.VideoCapture object and stores it in session state for
    use by the process_camera function.
    """
    if st.session_state.cap is None or not st.session_state.cap.isOpened():
        st.session_state.cap = cv2.VideoCapture(0)

def stop_camera():
    """
    Stop video capture and reset UI elements.
    
    Releases the camera resource, resets status/alert displays, and
    clears the rescue counter for the next session.
    """
    if st.session_state.cap is not None and st.session_state.cap.isOpened():
        st.session_state.cap.release()
        st.session_state.cap = None
    # Reset placeholder to default image
    st.session_state.placeholder.image(default_image, channels="RGB")

    st.session_state.info_placeholder.info(st.session_state.alert_msg_sent)

    st.session_state.current_status = "Waiting"
    st.session_state.alert = "None"
def alert_message_on():
    """
    Send an SMS alert via Twilio when a rescue signal is detected.
    
    Sends an emergency message with:
    - Timestamp of the alert
    - Google Maps location link
    - Alert count
    
    Returns:
        str: Confirmation message with alert count
    
    Note:
        Requires valid Twilio credentials (account_sid, auth_token)
        and configured phone numbers (from_number, to_number)
    """

    account_sid = os.getenv('TWILIO_ACCOUNT_SID')
    auth_token = os.getenv('TWILIO_AUTH_TOKEN')
    from_phone = os.getenv('TWILIO_FROM_PHONE')
    to_phone = os.getenv('TWILIO_TO_PHONE')
    
    # Validate credentials are set
    if not all([account_sid, auth_token, from_phone, to_phone]):
        st.error("❌ Twilio credentials not configured. Please check your .env file.")
        return "Error: Missing Twilio credentials"
    
    sent_cnt = st.session_state.rescue_cnt
    
    try:
        client = Client(account_sid, auth_token)
        message = client.messages.create(
            from_=from_phone,
            body=f"""\nð¨ **Rescue Alert** ð¨\n
                \nDate & Time: {st.session_state.current_datetime}\n
                \nLocation: https://www.google.com/maps?q={st.session_state.latitude} , {st.session_state.longitude}\n
                \nThank you.\n
                """,
            to=to_phone)
        
        print(f"Alert sent successfully - Message SID: {message.sid}")
        return f'Alert successfully sent : {sent_cnt}'
    
    except Exception as e:
        st.error(f"❌ Error sending alert: {str(e)}")
        print(f"Error sending Twilio message: {str(e)}")
        return f"Error sending alert: {str(e)}"

def alert_message_off():
    """
    Return a message indicating that alert messages are disabled.
    
    Returns:
        str: Status message indicating alerts are off
    """

# Sidebar for buttons
st.sidebar.title("Alert Message")

if st.sidebar.button('On'):
    st.session_state.placeholder.image(default_image, channels="RGB")
    st.session_state.alert_msg_sent="Message alert is on"
    st.session_state.info_placeholder.info(st.session_state.alert_msg_sent)
    st.session_state.on_alert_message=True
    

if st.sidebar.button('Off'):
    st.session_state.placeholder.image(default_image, channels="RGB")
    st.session_state.alert_msg_sent='Message alert is off'
    st.session_state.info_placeholder.info(st.session_state.alert_msg_sent)
    st.session_state.on_alert_message=False

location = streamlit_geolocation()
if location:
    st.session_state.latitude = location["latitude"]
    st.session_state.longitude = location["longitude"]
else:
    st.session_state.latitude = None
    st.session_state.longitude = None

# Sidebar for buttons
st.sidebar.title("Webcam")

# Sidebar buttons
if st.sidebar.button("Start"):
    start_camera()
    process_camera(st.session_state.placeholder,st.session_state.info_placeholder)

if st.sidebar.button("Stop"):
    st.session_state.rescue_cnt=0
    st.session_state.alert_msg_sent=f'Alert successfully sent : {st.session_state.rescue_cnt}'
    st.session_state.info_placeholder.info(st.session_state.alert_msg_sent)
    stop_camera()
def process_uploaded_video(uploaded_file, placeholder, info_placeholder):
    """
    Process and analyze an uploaded video file.
    
    Reads the video frame-by-frame, detects hand gestures, and sends alerts
    if rescue signals are detected (same as real-time camera processing).
    
    Args:
        uploaded_file (streamlit.UploadedFile): Video file uploaded via Streamlit
        placeholder (streamlit.delta_generator.DeltaGenerator): Container for video display
        info_placeholder (streamlit.delta_generator.DeltaGenerator): Container for status messages
    
    Returns:
        None: Updates placeholders with video frames and alert information
    """
    st.session_state.cap = cv2.VideoCapture(uploaded_file)
    process_camera(placeholder, info_placeholder)
    st.session_state.cap.release()

# Sidebar for buttons
st.sidebar.title("Video Upload")   

# File uploader for video upload
uploaded_video = st.sidebar.file_uploader("Upload a video file", type=["mp4"])
if uploaded_video is not None:
    # Save uploaded video to a temporary file
    temp_file_path = f"temp_{uploaded_video.name}"
    with open(temp_file_path, "wb") as f:
        f.write(uploaded_video.getbuffer())
    st.session_state.placeholder.image(default_image, channels="RGB")
    st.session_state.info_placeholder.info(st.session_state.alert_msg_sent)
    # Process the uploaded video
    #st.sidebar.title("Process Uploaded Video")
    if st.sidebar.button("Start",key="123456"):
        
        process_uploaded_video(temp_file_path, st.session_state.placeholder, st.session_state.info_placeholder)
    if st.sidebar.button("Stop",key="56678543"):
        st.session_state.rescue_cnt=0
        st.session_state.alert_msg_sent=f'Alert successfully sent : {st.session_state.rescue_cnt}'
        st.session_state.info_placeholder.info(st.session_state.alert_msg_sent)
        stop_camera()    

else:
    st.session_state.placeholder.image(default_image, channels="RGB")
    st.session_state.info_placeholder.info(st.session_state.alert_msg_sent)
#st.sidebar.text('ð¡ï¸ Save Humanity')
with st.sidebar.empty():
    st.markdown(
        """
        <div>
            <b>ð¡ï¸ Save Humanity ð¡ï¸</b>
        </div>
        """,
        unsafe_allow_html=True,
    )