"""
Zoom API Integration Helper
Uses Zoom REST API with Server-to-Server OAuth
"""
import requests
import jwt
import time
from datetime import datetime, timedelta
from django.conf import settings


class ZoomAPIClient:
    """
    Helper class for Zoom API integration
    Requires Server-to-Server OAuth app credentials from Zoom Marketplace
    """
    
    def __init__(self):
        self.account_id = settings.ZOOM_ACCOUNT_ID
        self.client_id = settings.ZOOM_API_KEY
        self.client_secret = settings.ZOOM_API_SECRET
        self.base_url = "https://api.zoom.us/v2"
        self.token = None
        self.token_expires_at = None
    
    def get_access_token(self):
        """
        Get OAuth access token for Server-to-Server OAuth
        """
        # Return cached token if still valid
        if self.token and self.token_expires_at and datetime.now() < self.token_expires_at:
            return self.token
        
        # Request new token
        token_url = "https://zoom.us/oauth/token"
        
        data = {
            'grant_type': 'account_credentials',
            'account_id': self.account_id
        }
        
        response = requests.post(
            token_url,
            data=data,
            auth=(self.client_id, self.client_secret)
        )
        
        if response.status_code == 200:
            token_data = response.json()
            self.token = token_data['access_token']
            # Set expiration 5 minutes before actual expiration for safety
            self.token_expires_at = datetime.now() + timedelta(seconds=token_data['expires_in'] - 300)
            return self.token
        else:
            raise Exception(f"Failed to get Zoom access token: {response.text}")
    
    def create_meeting(self, topic, start_time, duration_minutes, agenda="", timezone="Africa/Addis_Ababa"):
        """
        Create a Zoom meeting
        
        Args:
            topic: Meeting topic/title
            start_time: Meeting start time (datetime object)
            duration_minutes: Duration in minutes
            agenda: Meeting agenda/description
            timezone: Timezone for the meeting
        
        Returns:
            dict: Meeting details including join URL, meeting ID, and password
        """
        if not all([self.account_id, self.client_id, self.client_secret]):
            # Return mock data if Zoom credentials not configured
            return {
                'id': f'mock_{int(time.time())}',
                'join_url': 'https://zoom.us/j/mock-meeting',
                'password': 'mock123',
                'start_url': 'https://zoom.us/s/mock-meeting'
            }
        
        token = self.get_access_token()
        
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
        
        # Format start time for Zoom API
        start_time_str = start_time.strftime('%Y-%m-%dT%H:%M:%S')
        
        data = {
            'topic': topic,
            'type': 2,  # Scheduled meeting
            'start_time': start_time_str,
            'duration': duration_minutes,
            'timezone': timezone,
            'agenda': agenda,
            'settings': {
                'host_video': True,
                'participant_video': True,
                'join_before_host': False,
                'mute_upon_entry': True,
                'watermark': False,
                'use_pmi': False,
                'approval_type': 2,  # No registration required
                'audio': 'both',
                'auto_recording': 'none'
            }
        }
        
        # Create meeting for the account (requires 'me' or user ID)
        url = f"{self.base_url}/users/me/meetings"
        
        response = requests.post(url, json=data, headers=headers)
        
        if response.status_code == 201:
            meeting_data = response.json()
            return {
                'id': str(meeting_data['id']),
                'join_url': meeting_data['join_url'],
                'password': meeting_data.get('password', ''),
                'start_url': meeting_data['start_url']
            }
        else:
            raise Exception(f"Failed to create Zoom meeting: {response.text}")
    
    def delete_meeting(self, meeting_id):
        """
        Delete a Zoom meeting
        
        Args:
            meeting_id: The meeting ID to delete
        
        Returns:
            bool: True if successful
        """
        if not all([self.account_id, self.client_id, self.client_secret]):
            return True  # Mock success
        
        token = self.get_access_token()
        
        headers = {
            'Authorization': f'Bearer {token}'
        }
        
        url = f"{self.base_url}/meetings/{meeting_id}"
        
        response = requests.delete(url, headers=headers)
        
        if response.status_code == 204:
            return True
        else:
            raise Exception(f"Failed to delete Zoom meeting: {response.text}")
    
    def get_meeting(self, meeting_id):
        """
        Get meeting details
        
        Args:
            meeting_id: The meeting ID
        
        Returns:
            dict: Meeting details
        """
        if not all([self.account_id, self.client_id, self.client_secret]):
            return None  # Mock
        
        token = self.get_access_token()
        
        headers = {
            'Authorization': f'Bearer {token}'
        }
        
        url = f"{self.base_url}/meetings/{meeting_id}"
        
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            return response.json()
        else:
            return None


def create_zoom_meeting(topic, start_time, duration_minutes, agenda=""):
    """
    Convenience function to create a Zoom meeting
    
    Args:
        topic: Meeting topic
        start_time: Start time (datetime)
        duration_minutes: Duration in minutes
        agenda: Meeting agenda
    
    Returns:
        dict: Meeting details
    """
    client = ZoomAPIClient()
    return client.create_meeting(topic, start_time, duration_minutes, agenda)


def delete_zoom_meeting(meeting_id):
    """
    Convenience function to delete a Zoom meeting
    
    Args:
        meeting_id: Meeting ID to delete
    
    Returns:
        bool: Success status
    """
    client = ZoomAPIClient()
    return client.delete_meeting(meeting_id)
