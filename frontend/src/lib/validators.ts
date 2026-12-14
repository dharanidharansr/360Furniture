import { z } from "zod";

export const loginSchema = z.object({
  email: z.string().trim().min(3, "Enter your email or username"),
  password: z.string().min(1, "Enter your password"),
});

export const registerCustomerSchema = z.object({
  full_name: z.string().trim().min(2, "Full name is required"),
  email: z.string().trim().email("Enter a valid email address"),
  mobile_no: z.string().trim().min(7, "Valid mobile number is required"),
  password: z.string().min(8, "Use at least 8 characters with letters, numbers, and symbols"),
  address_line1: z.string().trim().optional(),
  city: z.string().trim().optional(),
  state: z.string().trim().optional(),
  pincode: z
    .string()
    .trim()
    .refine((v) => !v || /^\d{6}$/.test(v), "Enter a valid 6-digit pincode")
    .optional(),
});

export const registerDealerSchema = z.object({
  company_name: z.string().trim().min(2, "Business name is required"),
  contact_name: z.string().trim().min(2, "Contact person is required"),
  email: z.string().trim().email("Enter a valid business email"),
  mobile_no: z.string().trim().min(7, "Valid business phone is required"),
  password: z.string().min(8, "Use at least 8 characters with letters, numbers, and symbols"),
  gstin: z.string().trim().optional(),
  address_line1: z.string().trim().optional(),
  city: z.string().trim().optional(),
  state: z.string().trim().optional(),
  pincode: z
    .string()
    .trim()
    .refine((v) => !v || /^\d{6}$/.test(v), "Enter a valid 6-digit pincode")
    .optional(),
});

export const addressSchema = z.object({
  address_title: z.string().trim().min(2, "Address label is required"),
  address_line1: z.string().trim().min(4, "Street address is required"),
  address_line2: z.string().trim().optional(),
  city: z.string().trim().min(2, "City is required"),
  state: z.string().trim().min(2, "State is required"),
  pincode: z.string().trim().regex(/^\d{6}$/, "Enter a valid 6-digit Indian pincode"),
  phone: z.string().trim().optional(),
});

export const supportSchema = z.object({
  category: z.enum([
    "Product Enquiry",
    "Delivery Enquiry",
    "Damaged Product",
    "Cancellation Request",
    "Billing Enquiry",
    "Other Enquiry",
  ]),
  reference: z.string().trim().optional(),
  details: z.string().trim().min(5, "Please describe your enquiry (at least 5 characters)"),
});
