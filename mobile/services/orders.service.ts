import api from './api';
import { Order, CreateOrderPayload, PaymentTransaction } from '../types';

export const ordersService = {
  async getUserOrders(userId: string): Promise<Order[]> {
    const { data } = await api.get(`/api/orders/user/${userId}`);
    return Array.isArray(data) ? data : [];
  },

  async getUserPayments(userId: string): Promise<PaymentTransaction[]> {
    const { data } = await api.get(`/api/payments/user/${userId}`);
    return Array.isArray(data) ? data : [];
  },

  async createOrder(payload: CreateOrderPayload) {
    const { data } = await api.post('/api/orders/create', payload);
    if (data && !data.error) {
      return data;
    }
    throw new Error(data?.detail || data?.error || 'Order creation failed');
  },

  async cancelOrder(orderId: number) {
    const { data } = await api.put(`/api/orders/${orderId}/cancel`);
    return data;
  },

  async createRazorpayOrder(
    amount: number,
    metadata?: {
      items?: Array<{ product_id: number; quantity: number; price?: number }>;
      receipt?: string;
      notes?: Record<string, any>;
    }
  ) {
    const cleanAmount = Number(amount) || 0;
    const receipt = metadata?.receipt || `rcpt_${Date.now()}`;

    const { data } = await api.post('/api/orders/razorpay/create-order', {
      amount: cleanAmount,
      items: metadata?.items || [],
      receipt,
      notes: metadata?.notes || {},
    });
    if (data?.order?.id) {
      return data;
    }

    throw new Error(data?.detail || data?.error || 'Unable to initialize payment gateway');
  },
};
