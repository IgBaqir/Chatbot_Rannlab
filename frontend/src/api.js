import axios from 'axios';

const API_BASE_URL = import.meta.env?.VITE_API_BASE_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
});

export const sendMessage = async (message, sessionId, domain, userToken = null, candidateData = null) => {
  try {
    const response = await api.post('/chat', {
      message,
      session_id: sessionId,
      domain,
      user_token: userToken,
      candidate_data: candidateData,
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

export const adminLogin = async (email, password) => {
  const response = await api.post('/admin/login', { email, password });
  return response.data;
};

const adminHeaders = (adminToken) => adminToken ? { Authorization: `Bearer ${adminToken}` } : {};

export const getAllTickets = async (adminToken) => {
  try {
    const response = await api.get('/admin/tickets', { headers: adminHeaders(adminToken) });
    return response.data;
  } catch (error) {
    console.error('Failed to fetch tickets:', error);
    throw error;
  }
};

export const updateTicket = async (ticketId, updates, adminToken) => {
  try {
    const response = await api.patch(`/admin/tickets/${ticketId}`, updates, { headers: adminHeaders(adminToken) });
    return response.data;
  } catch (error) {
    console.error('Failed to update ticket:', error);
    throw error;
  }
};

export const getAllCandidates = async (adminToken) => {
  try {
    const response = await api.get('/admin/candidates', { headers: adminHeaders(adminToken) });
    return response.data;
  } catch (error) {
    console.error('Failed to fetch candidates:', error);
    throw error;
  }
};

export const getAllSessions = async (adminToken) => {
  try {
    const response = await api.get('/admin/sessions', { headers: adminHeaders(adminToken) });
    return response.data;
  } catch (error) {
    console.error('Failed to fetch sessions:', error);
    throw error;
  }
};

export const getAiInterest = async (adminToken) => {
  try {
    const response = await api.get('/admin/ai-interest', { headers: adminHeaders(adminToken) });
    return response.data;
  } catch (error) {
    console.error('Failed to fetch AI interest:', error);
    throw error;
  }
};
