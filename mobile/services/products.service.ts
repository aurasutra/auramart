import api from './api';
import { Product, Category } from '../types';

export const PHARMACY_CATEGORIES: Category[] = [
  { id: 1, name: 'OTC Medicines' },
  { id: 2, name: 'Prescription Medicines' },
  { id: 3, name: 'First Aid' },
  { id: 4, name: 'Personal Care' },
  { id: 5, name: 'Health Monitoring' },
  { id: 6, name: 'Baby Care' },
  { id: 7, name: 'Healthcare Devices' },
  { id: 8, name: 'Ayurvedic Care' },
];

export const PHARMACY_PRODUCTS: Product[] = [
  {
    id: 1,
    title: 'Crocin 500mg Advanced Pain Relief (Strip of 15)',
    price: 38,
    description: 'Relieves mild to moderate pain such as headache, bodyache, toothache, and reduces fever. Contains Paracetamol 500mg.',
    category: 'OTC Medicines',
    image_url: 'https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?w=600&auto=format&fit=crop&q=80',
    sold: true,
    is_sale: true,
    stock: 25,
  },
  {
    id: 2,
    title: 'Presalaya Immunity Boost Softgels (60 Count)',
    price: 450,
    description: 'Herbal immunity booster softgels formulated with Giloy, Tulsi, and Ashwagandha to support daily wellness.',
    category: 'Personal Care',
    image_url: 'https://images.unsplash.com/photo-1577401239170-897942555fb3?w=600&auto=format&fit=crop&q=80',
    sold: true,
    is_sale: false,
    stock: 40,
  },
  {
    id: 3,
    title: 'Accu-Chek Instant Blood Glucose Meter Kit',
    price: 1299,
    description: 'Easy-to-use blood glucose monitoring system with instant clarity target range indicator.',
    category: 'Health Monitoring',
    image_url: 'https://images.unsplash.com/photo-1615461066841-6116e61058f4?w=600&auto=format&fit=crop&q=80',
    sold: true,
    is_sale: true,
    stock: 12,
  },
  {
    id: 4,
    title: 'Dettol Antiseptic Liquid (500ml Bottle)',
    price: 195,
    description: 'Trusted antiseptic disinfectant liquid for first aid, surface cleaning, and personal hygiene.',
    category: 'First Aid',
    image_url: 'https://images.unsplash.com/photo-1603398938378-e54eab446dde?w=600&auto=format&fit=crop&q=80',
    sold: true,
    is_sale: true,
    stock: 50,
  },
  {
    id: 5,
    title: 'Omron M3 Automatic Blood Pressure Monitor',
    price: 2150,
    description: 'Fully automatic digital blood pressure monitor with Intellisense technology for comfortable inflation.',
    category: 'Healthcare Devices',
    image_url: 'https://images.unsplash.com/photo-1576091160550-2173dba999ef?w=600&auto=format&fit=crop&q=80',
    sold: true,
    is_sale: false,
    stock: 8,
  },
  {
    id: 6,
    title: 'Vicks Vaporub Fast Relief Balm (50g Jar)',
    price: 145,
    description: 'Provides quick relief from 6 cold symptoms: cough, nasal congestion, body ache, headache, muscle stiffness.',
    category: 'OTC Medicines',
    image_url: 'https://images.unsplash.com/photo-1556228720-195a672e8a03?w=600&auto=format&fit=crop&q=80',
    sold: true,
    is_sale: false,
    stock: 35,
  },
  {
    id: 7,
    title: 'Himalaya Wellness Ashwagandha Stress Care (60 Tabs)',
    price: 220,
    description: 'Ayurvedic formulation for building natural resistance against stress, exhaustion and seasonal infections.',
    category: 'Personal Care',
    image_url: 'https://images.unsplash.com/photo-1607613009820-a29f7bb81c04?w=600&auto=format&fit=crop&q=80',
    sold: true,
    is_sale: true,
    stock: 18,
  },
  {
    id: 8,
    title: 'Disprin Soluble Analgesic 500mg (Strip of 10)',
    price: 24,
    description: 'Fast-dissolving effervescent Aspirin tablets for quick pain relief.',
    category: 'OTC Medicines',
    image_url: 'https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?w=600&auto=format&fit=crop&q=80',
    sold: true,
    is_sale: false,
    stock: 60,
  },
  {
    id: 17,
    title: 'Dabur Chyawanprash Awaleha 2X Immunity (500g Jar)',
    price: 245,
    description: 'Authentic Ayurvedic formula with 40+ herbs including Amla and Ashwagandha to build 2X immunity.',
    category: 'Ayurvedic Care',
    image_url: 'https://images.unsplash.com/photo-1617897903246-719242758050?w=600&auto=format&fit=crop&q=80',
    sold: true,
    is_sale: true,
    stock: 80,
  },
  {
    id: 18,
    title: 'Himalaya Liv.52 Liver Care Daily Detox (100 Tabs)',
    price: 170,
    description: 'Herbal formulation to support optimal hepatic function and detoxify the liver naturally.',
    category: 'Ayurvedic Care',
    image_url: 'https://images.unsplash.com/photo-1512069772995-ec65ed45afd6?w=600&auto=format&fit=crop&q=80',
    sold: true,
    is_sale: false,
    stock: 100,
  },
  {
    id: 20,
    title: 'Dabur Pudin Hara Pearls Fast Acidity Relief (Strip of 10)',
    price: 32,
    description: 'Liquid mint pearls for fast, cooling relief from stomach gas and burning indigestion.',
    category: 'Ayurvedic Care',
    image_url: 'https://images.unsplash.com/photo-1587854692152-cbe660dbde88?w=600&auto=format&fit=crop&q=80',
    sold: true,
    is_sale: false,
    stock: 150,
  },
  {
    id: 24,
    title: 'Dolo 650 Paracetamol Antipyretic Tablets (Strip of 15)',
    price: 34,
    description: 'Proven 650mg paracetamol formulation for fast relief from high fever and body ache.',
    category: 'OTC Medicines',
    image_url: 'https://images.unsplash.com/photo-1587854692152-cbe660dbde88?w=600&auto=format&fit=crop&q=80',
    sold: true,
    is_sale: false,
    stock: 200,
  },
];

export const productsService = {
  async getAll(params?: {
    category?: string;
    min_price?: number;
    max_price?: number;
    search?: string;
  }): Promise<Product[]> {
    try {
      const { data } = await api.get('/api/products/', { params });
      if (Array.isArray(data) && data.length > 0) {
        // If API returns products, check if they are generic and map or return
        const isGeneric = data.some((p: Product) =>
          ['Electronics', 'Clothing', 'Home', 'Books', 'Yoga Mat Premium', 'Organic Face Moisturizer'].includes(p.category) ||
          ['Electronics', 'Clothing', 'Home', 'Books', 'Yoga Mat Premium', 'Organic Face Moisturizer'].includes(p.title)
        );
        if (!isGeneric) {
          return data;
        }
      }
    } catch {
      // Fallback on network/API failure
    }

    // Return pharmacy products
    let list = PHARMACY_PRODUCTS;
    if (params?.category) {
      list = list.filter((p) => p.category.toLowerCase() === params.category!.toLowerCase());
    }
    if (params?.search) {
      const q = params.search.toLowerCase();
      list = list.filter((p) => p.title.toLowerCase().includes(q) || p.category.toLowerCase().includes(q));
    }
    return list;
  },

  async getById(id: number): Promise<Product> {
    try {
      const { data } = await api.get(`/api/products/${id}`);
      if (data && data.title && !['Organic Face Moisturizer', 'Yoga Mat Premium'].includes(data.title)) {
        return data;
      }
    } catch {
      // Fallback
    }

    const match = PHARMACY_PRODUCTS.find((p) => p.id === Number(id));
    return match || PHARMACY_PRODUCTS[0];
  },

  async getCategories(): Promise<Category[]> {
    try {
      const { data } = await api.get('/api/products/categories');
      if (Array.isArray(data) && data.length > 0) {
        const isGeneric = data.some((c: Category) =>
          ['Electronics', 'Clothing', 'Home', 'Books'].includes(c.name)
        );
        if (!isGeneric) {
          return data;
        }
      }
    } catch {
      // Fallback
    }

    return PHARMACY_CATEGORIES;
  },

  async getMostBought(): Promise<Array<{ product_id: number; sum: number }>> {
    try {
      const { data } = await api.get('/api/products/most-bought');
      return data;
    } catch {
      return [
        { product_id: 1, sum: 150 },
        { product_id: 3, sum: 95 },
        { product_id: 4, sum: 80 },
      ];
    }
  },
};
