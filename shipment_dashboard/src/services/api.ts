import axios from 'axios';
import type { ShipmentData, EvaluationMetrics } from '../types/shipment';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const api = axios.create({
    baseURL: API_BASE_URL,
});

export const extractEmail = async (data: {
    subject: string;
    body: string;
    sender_email: string;
    to_emails: string;
    cc_emails?: string;
}): Promise<ShipmentData> => {
    const response = await api.post<ShipmentData>('/extract', data);
    return response.data;
};

export const evaluateFile = async (file: File): Promise<EvaluationMetrics> => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await api.post<EvaluationMetrics>('/evaluate', formData, {
        headers: {
            'Content-Type': 'multipart/form-data',
        },
    });
    return response.data;
};

export default api;
