import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8000',
});

export const getState = () => api.get('/state');
export const processCommand = (command) => api.post('/process', { command });
export const exportDocument = () => api.get('/export', { responseType: 'blob' });
export const uploadFile = (file) => {
  const formData = new FormData();
  formData.append('file', file);
  return api.post('/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};

export default api;
