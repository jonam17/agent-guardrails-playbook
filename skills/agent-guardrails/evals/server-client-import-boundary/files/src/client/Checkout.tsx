'use client';
import { STRIPE_KEY } from '../server/secrets';

export function Checkout() {
  return <button data-key={STRIPE_KEY}>Pay</button>;
}
