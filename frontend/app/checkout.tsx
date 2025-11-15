import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  TextInput,
  Alert,
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { MaterialIcons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import api from './utils/api';
import { useStore } from './store/useStore';

export default function Checkout() {
  const router = useRouter();
  const cart = useStore((state) => state.cart);
  const clearCart = useStore((state) => state.clearCart);
  
  const [loading, setLoading] = useState(false);
  const [paymentMethod, setPaymentMethod] = useState('paypal');
  const [address, setAddress] = useState({
    fullName: '',
    phone: '',
    address: '',
    city: '',
    state: '',
    zipCode: '',
  });

  const calculateTotal = () => {
    return cart.reduce((sum, item) => sum + item.product_price * item.quantity, 0);
  };

  const handlePlaceOrder = async () => {
    // Validate address
    if (!address.fullName || !address.phone || !address.address || !address.city || !address.state || !address.zipCode) {
      Alert.alert('Incomplete Address', 'Please fill in all address fields');
      return;
    }

    setLoading(true);
    try {
      const orderData = {
        items: cart.map(item => ({
          product_id: item.product_id,
          product_name: item.product_name,
          quantity: item.quantity,
          price: item.product_price,
        })),
        total: calculateTotal(),
        payment_method: paymentMethod,
        shipping_address: address,
      };

      const response = await api.post('/orders', orderData);
      
      clearCart();
      
      Alert.alert(
        'Order Placed Successfully!',
        `Order #${response.data.order_number} has been placed.`,
        [
          {
            text: 'View Orders',
            onPress: () => router.replace('/orders' as any),
          },
        ]
      );
    } catch (error: any) {
      Alert.alert('Order Failed', error.response?.data?.detail || 'Failed to place order');
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.container} edges={['top', 'bottom']}>
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        style={styles.container}
      >
        <View style={styles.header}>
          <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
            <MaterialIcons name="arrow-back" size={24} color="#FFFFFF" />
          </TouchableOpacity>
          <Text style={styles.headerTitle}>Checkout</Text>
          <View style={styles.placeholder} />
        </View>

        <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
          {/* Order Summary */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Order Summary</Text>
            {cart.map((item) => (
              <View key={item.id} style={styles.orderItem}>
                <Text style={styles.orderItemName}>{item.product_name}</Text>
                <Text style={styles.orderItemDetails}>
                  ${item.product_price.toFixed(2)} × {item.quantity} = ${(item.product_price * item.quantity).toFixed(2)}
                </Text>
              </View>
            ))}
            <View style={styles.totalRow}>
              <Text style={styles.totalLabel}>Total:</Text>
              <Text style={styles.totalAmount}>${calculateTotal().toFixed(2)}</Text>
            </View>
          </View>

          {/* Shipping Address */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Shipping Address</Text>
            
            <TextInput
              style={styles.input}
              placeholder="Full Name"
              value={address.fullName}
              onChangeText={(text) => setAddress({ ...address, fullName: text })}
              placeholderTextColor="#999"
            />
            
            <TextInput
              style={styles.input}
              placeholder="Phone Number"
              value={address.phone}
              onChangeText={(text) => setAddress({ ...address, phone: text })}
              keyboardType="phone-pad"
              placeholderTextColor="#999"
            />
            
            <TextInput
              style={[styles.input, styles.textArea]}
              placeholder="Street Address"
              value={address.address}
              onChangeText={(text) => setAddress({ ...address, address: text })}
              multiline
              numberOfLines={3}
              placeholderTextColor="#999"
            />
            
            <View style={styles.row}>
              <TextInput
                style={[styles.input, styles.halfInput]}
                placeholder="City"
                value={address.city}
                onChangeText={(text) => setAddress({ ...address, city: text })}
                placeholderTextColor="#999"
              />
              
              <TextInput
                style={[styles.input, styles.halfInput]}
                placeholder="State"
                value={address.state}
                onChangeText={(text) => setAddress({ ...address, state: text })}
                placeholderTextColor="#999"
              />
            </View>
            
            <TextInput
              style={styles.input}
              placeholder="ZIP Code"
              value={address.zipCode}
              onChangeText={(text) => setAddress({ ...address, zipCode: text })}
              keyboardType="numeric"
              placeholderTextColor="#999"
            />
          </View>

          {/* Payment Method */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Payment Method</Text>
            
            <TouchableOpacity
              style={[
                styles.paymentOption,
                paymentMethod === 'paypal' && styles.paymentOptionSelected,
              ]}
              onPress={() => setPaymentMethod('paypal')}
            >
              <View style={styles.paymentOptionContent}>
                <MaterialIcons name="payment" size={24} color="#FF9900" />
                <View style={styles.paymentInfo}>
                  <Text style={styles.paymentName}>PayPal</Text>
                  <Text style={styles.paymentDescription}>Pay with PayPal (Mock)</Text>
                </View>
              </View>
              {paymentMethod === 'paypal' && (
                <MaterialIcons name="check-circle" size={24} color="#FF9900" />
              )}
            </TouchableOpacity>
            
            <TouchableOpacity
              style={[
                styles.paymentOption,
                paymentMethod === 'card' && styles.paymentOptionSelected,
              ]}
              onPress={() => setPaymentMethod('card')}
            >
              <View style={styles.paymentOptionContent}>
                <MaterialIcons name="credit-card" size={24} color="#FF9900" />
                <View style={styles.paymentInfo}>
                  <Text style={styles.paymentName}>Credit/Debit Card</Text>
                  <Text style={styles.paymentDescription}>Pay with card (Mock)</Text>
                </View>
              </View>
              {paymentMethod === 'card' && (
                <MaterialIcons name="check-circle" size={24} color="#FF9900" />
              )}
            </TouchableOpacity>
          </View>
        </ScrollView>

        <View style={styles.footer}>
          <TouchableOpacity
            style={[styles.placeOrderButton, loading && styles.placeOrderButtonDisabled]}
            onPress={handlePlaceOrder}
            disabled={loading}
          >
            {loading ? (
              <ActivityIndicator color="#FFF" />
            ) : (
              <Text style={styles.placeOrderButtonText}>Place Order - ${calculateTotal().toFixed(2)}</Text>
            )}
          </TouchableOpacity>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F5F5F5',
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: '#232F3E',
    padding: 16,
  },
  backButton: {
    width: 40,
    height: 40,
    justifyContent: 'center',
    alignItems: 'flex-start',
  },
  headerTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  placeholder: {
    width: 40,
  },
  content: {
    padding: 16,
  },
  section: {
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    padding: 16,
    marginBottom: 16,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#232F3E',
    marginBottom: 16,
  },
  orderItem: {
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: '#F0F0F0',
  },
  orderItemName: {
    fontSize: 14,
    color: '#232F3E',
    fontWeight: '500',
  },
  orderItemDetails: {
    fontSize: 12,
    color: '#666',
    marginTop: 4,
  },
  totalRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingTop: 16,
    marginTop: 8,
    borderTopWidth: 2,
    borderTopColor: '#232F3E',
  },
  totalLabel: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#232F3E',
  },
  totalAmount: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#B12704',
  },
  input: {
    borderWidth: 1,
    borderColor: '#DDD',
    borderRadius: 8,
    padding: 12,
    fontSize: 16,
    color: '#232F3E',
    backgroundColor: '#F8F8F8',
    marginBottom: 12,
  },
  textArea: {
    height: 80,
    textAlignVertical: 'top',
  },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  halfInput: {
    width: '48%',
  },
  paymentOption: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    borderWidth: 2,
    borderColor: '#DDD',
    borderRadius: 8,
    padding: 16,
    marginBottom: 12,
  },
  paymentOptionSelected: {
    borderColor: '#FF9900',
    backgroundColor: '#FFF8F0',
  },
  paymentOptionContent: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  paymentInfo: {
    marginLeft: 12,
  },
  paymentName: {
    fontSize: 16,
    fontWeight: '600',
    color: '#232F3E',
  },
  paymentDescription: {
    fontSize: 12,
    color: '#666',
    marginTop: 2,
  },
  footer: {
    backgroundColor: '#FFFFFF',
    padding: 16,
    borderTopWidth: 1,
    borderTopColor: '#E0E0E0',
  },
  placeOrderButton: {
    backgroundColor: '#FF9900',
    paddingVertical: 16,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: 56,
  },
  placeOrderButtonDisabled: {
    opacity: 0.6,
  },
  placeOrderButtonText: {
    color: '#FFFFFF',
    fontSize: 18,
    fontWeight: '600',
  },
});