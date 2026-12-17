import api from './api';
import { UserProfile, Address } from '../types';

export const usersService = {
  async syncProfile(profileData: {
    id: string;
    email?: string;
    name?: string;
    avatar_url?: string;
    phone?: string;
  }): Promise<UserProfile> {
    const { data } = await api.post('/api/users/sync', profileData);
    if (data && !data.error) return data;
    throw new Error(data?.detail || data?.error || 'Profile sync failed');
  },

  async getProfile(userId: string): Promise<UserProfile> {
    const { data } = await api.get(`/api/users/${userId}`);
    if (data && !data.error) return data;
    throw new Error(data?.detail || data?.error || 'Profile fetch failed');
  },

  async updateProfile(
    userId: string,
    updates: Partial<Pick<UserProfile, 'name' | 'phone' | 'avatar_url' | 'email'>>
  ) {
    const { data } = await api.put(`/api/users/${userId}`, updates);
    return data;
  },

  async updateAvatar(userId: string, avatarUrl: string) {
    const { data } = await api.put(`/api/users/${userId}/avatar`, {
      avatar_url: avatarUrl,
    });
    return data;
  },

  async uploadAvatarFile(
    userId: string,
    fileUri: string,
    mimeType: string = 'image/jpeg'
  ): Promise<{ url: string }> {
    const formData = new FormData();
    const filename = fileUri.split('/').pop() || `avatar_${Date.now()}.jpg`;
    formData.append('file', {
      uri: fileUri,
      name: filename,
      type: mimeType,
    } as any);

    const { data } = await api.post(`/api/users/${userId}/avatar-upload`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return data;
  },

  async getAddress(userId: string): Promise<Address | null> {
    if (!userId || userId === 'guest') return null;
    try {
      const { data } = await api.get(`/api/users/${userId}/address`);
      if (data && Object.keys(data).length > 0 && data.street) {
        return data;
      }
      return null;
    } catch {
      return null;
    }
  },

  async saveAddress(
    userId: string,
    address: Omit<Address, 'id' | 'user_id' | 'created_at' | 'updated_at'>
  ) {
    if (!userId || userId === 'guest') return { status: 'ok' };
    const { data } = await api.post(`/api/users/${userId}/address`, address);
    return data;
  },
};
