'use client';
import { getProducts } from '@/server/db';

export function ProductList() {
  return <ul>{String(getProducts)}</ul>;
}
