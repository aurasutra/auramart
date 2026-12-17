import api from './api';
import { CartItem } from '../types';

export const cartService = {
  /**
   * Fetch all cart items for the authenticated user.
   */
  async getCart(userId: string): Promise<CartItem[]> {
    if (!userId || userId === 'guest') {
      return [];
    }
    const { data } = await api.get(`/api/cart/${userId}`);
    return Array.isArray(data) ? data : [];
  },

  /**
   * Add a product to the authenticated user's cart.
   */
  async addToCart(
    userId: string,
    productId: number,
    quantity: number = 1
  ): Promise<{ cart_id?: number; item_id?: number } | null> {
    if (!userId || userId === 'guest') {
      return null;
    }
    const { data } = await api.post(`/api/cart/${userId}/add`, {
      product_id: productId,
      quantity,
    });
    return data || null;
  },

  /**
   * Update quantity of a cart item.
   */
  async updateQuantity(userId: string, cartItemId: number, quantity: number) {
    if (!userId || userId === 'guest') return;
    await api.put(`/api/cart/${userId}/update/${cartItemId}`, null, {
      params: { quantity },
    });
  },

  /**
   * Remove an item from the cart.
   */
  async removeItem(userId: string, cartItemId: number) {
    if (!userId || userId === 'guest') return;
    await api.delete(`/api/cart/${userId}/remove/${cartItemId}`);
  },

  /**
   * Clear all items in the cart.
   */
  async clearCart(userId: string) {
    if (!userId || userId === 'guest') return;
    await api.delete(`/api/cart/${userId}/clear`);
  },
};
