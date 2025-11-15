import { create } from 'zustand';
import AsyncStorage from '@react-native-async-storage/async-storage';

interface User {
  id: string;
  email: string;
  username: string;
}

interface CartItem {
  id: string;
  product_id: string;
  product_name: string;
  product_price: number;
  product_image: string;
  quantity: number;
}

interface AppState {
  user: User | null;
  token: string | null;
  cart: CartItem[];
  cartCount: number;
  isLoading: boolean;
  
  setUser: (user: User | null) => void;
  setToken: (token: string | null) => Promise<void>;
  setCart: (cart: CartItem[]) => void;
  addToCart: (item: CartItem) => void;
  removeFromCart: (itemId: string) => void;
  updateCartItemQuantity: (itemId: string, quantity: number) => void;
  clearCart: () => void;
  logout: () => Promise<void>;
  setLoading: (loading: boolean) => void;
}

export const useStore = create<AppState>((set) => ({
  user: null,
  token: null,
  cart: [],
  cartCount: 0,
  isLoading: false,
  
  setUser: (user) => set({ user }),
  
  setToken: async (token) => {
    if (token) {
      await AsyncStorage.setItem('token', token);
    } else {
      await AsyncStorage.removeItem('token');
    }
    set({ token });
  },
  
  setCart: (cart) => set({ cart, cartCount: cart.reduce((sum, item) => sum + item.quantity, 0) }),
  
  addToCart: (item) => set((state) => {
    const existingItem = state.cart.find(i => i.product_id === item.product_id);
    let newCart;
    
    if (existingItem) {
      newCart = state.cart.map(i => 
        i.product_id === item.product_id 
          ? { ...i, quantity: i.quantity + item.quantity }
          : i
      );
    } else {
      newCart = [...state.cart, item];
    }
    
    return { 
      cart: newCart,
      cartCount: newCart.reduce((sum, i) => sum + i.quantity, 0)
    };
  }),
  
  removeFromCart: (itemId) => set((state) => {
    const newCart = state.cart.filter(item => item.id !== itemId);
    return { 
      cart: newCart,
      cartCount: newCart.reduce((sum, i) => sum + i.quantity, 0)
    };
  }),
  
  updateCartItemQuantity: (itemId, quantity) => set((state) => {
    const newCart = state.cart.map(item => 
      item.id === itemId ? { ...item, quantity } : item
    );
    return { 
      cart: newCart,
      cartCount: newCart.reduce((sum, i) => sum + i.quantity, 0)
    };
  }),
  
  clearCart: () => set({ cart: [], cartCount: 0 }),
  
  logout: async () => {
    await AsyncStorage.removeItem('token');
    set({ user: null, token: null, cart: [], cartCount: 0 });
  },
  
  setLoading: (loading) => set({ isLoading: loading }),
}));