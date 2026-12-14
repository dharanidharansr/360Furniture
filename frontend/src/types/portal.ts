export type PortalRole = "guest" | "customer" | "dealer" | "admin";

export interface PortalSession {
  role: PortalRole;
  user: string;
  full_name?: string;
  roles?: string[];
  customer?: string | null;
  customer_name?: string;
  customer_group?: string;
  portal_status?: string;
  language?: "en" | "ta" | "tanglish";
}

export interface ProductSummary {
  item_code: string;
  item_name: string;
  item_group: string;
  description: string;
  uom: string;
  rate: number | null;
  currency: string;
  price_available: boolean;
  availability: "in_stock" | "out_of_stock" | "unknown";
  available_qty: number | null;
  image: string | null;
  featured?: boolean;
}

export interface ProductDetail extends ProductSummary {
  stock_uom: string;
  supported_uoms: string[];
  quantity: number;
  amount: number | null;
  published: number;
}

export interface CategorySummary {
  name: string;
  count: number;
}

export interface CartItem {
  item_code: string;
  item_name: string;
  quantity: number;
  uom: string;
  rate: number;
  amount: number;
  currency: string;
  availability: "in_stock" | "out_of_stock" | "unknown";
  available_qty: number | null;
  image: string | null;
  requested_rate?: number | null;
  has_requested_rate?: boolean;
}

export interface CartState {
  entry_name?: string;
  items: CartItem[];
  subtotal: number;
  currency: string;
  delivery_date: string;
  po_reference: string;
  instructions?: string;
  shipping_address_name?: string;
}

export interface CustomerAddress {
  name: string;
  address_title: string;
  address_type: string;
  address_line1: string;
  address_line2?: string;
  city: string;
  state: string;
  pincode: string;
  country: string;
  phone?: string;
  display: string;
  is_shipping_address?: number;
  is_primary_address?: number;
}

export interface OrderSummaryRow {
  name: string;
  transaction_date: string;
  delivery_date: string;
  currency: string;
  grand_total: number;
  display_total: number;
  docstatus: number;
  status: string;
  stage: string;
  per_delivered: number;
  per_billed: number;
  po_no?: string;
}

export interface InvoiceRow {
  name: string;
  posting_date: string;
  due_date: string;
  currency: string;
  grand_total: number;
  display_total: number;
  outstanding_amount: number;
  paid_amount: number;
  status: string;
}

export interface SupportIssue {
  name: string;
  subject: string;
  customer?: string;
  issue_type?: string;
  status: string;
  priority?: string;
  description?: string;
  creation: string;
  modified: string;
}
