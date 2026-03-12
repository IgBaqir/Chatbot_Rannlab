import axios from 'axios';

const API_BASE_URL = 'http://localhost:8001/api';

const api = axios.create({
  baseURL: API_BASE_URL,
});

export const sendMessage = async (message, sessionId, domain, userToken = null) => {
  try {
    const response = await api.post('/chat', {
      message,
      session_id: sessionId,
      domain,
      user_token: userToken,
    });
    return response.data;
  } catch (error) {
    console.error('API call error:', error);
    throw error;
  }
};

export const uploadFile = async (file, sessionId) => {
  try {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('session_id', sessionId);
    
    const response = await api.post('/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  } catch (error) {
    console.error('File upload error:', error);
    throw error;
  }
};

export const getChatHistory = async (sessionId) => {
  try {
    const response = await api.get(`/chat/history/${sessionId}`);
    return response.data;
  } catch (error) {
    console.error('API call error:', error);
    throw error;
  }
};

export const getMockToken = async (details) => {
  try {
    // In a real app, you'd send details to an auth endpoint.
    // Here, we just generate a mock token on the backend with the details.
    const response = await api.post('/mock-token', details);
    return response.data.token;
  } catch (error) {
    console.error('Failed to fetch mock token:', error);
    return null;
  }
};

export const getTicket = async (ticketId) => {
  try {
    const response = await api.get(`/tickets/${ticketId}`);
    return response.data;
  } catch (error) {
    console.error('API call error:', error);
    throw error;
  }
};

export const getAllTickets = async () => {
  try {
    const response = await api.get('/admin/tickets');
    return response.data;
  } catch (error) {
    console.error('Failed to fetch tickets:', error);
    return [];
  }
};

export const getAllCandidates = async () => {
  try {
    const response = await api.get('/admin/candidates');
    return response.data;
  } catch (error) {
    console.error('Failed to fetch candidates:', error);
    return [];
  }
};
