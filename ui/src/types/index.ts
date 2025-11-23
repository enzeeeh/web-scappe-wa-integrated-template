/**
 * Type definitions for the Generic Web Scraper UI
 */

// API Response Types
export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  message?: string;
  error?: string;
}

// Item Types
export interface Item {
  id: number;
  title?: string;
  price?: number;
  category?: string;
  url?: string;
  description?: string;
  image_url?: string;
  date_posted?: string;
  source_url?: string;
  timestamp: string;
  raw_data: Record<string, any>;
}

export interface ItemCreate {
  title?: string;
  price?: number;
  category?: string;
  url?: string;
  description?: string;
  image_url?: string;
  date_posted?: string;
  source_url?: string;
  raw_data?: Record<string, any>;
  scraped_at?: string;
}

// Filter Types
export enum FilterOperator {
  EQUALS = 'equals',
  GREATER_THAN = 'gt',
  LESS_THAN = 'lt',
  GREATER_EQUAL = 'gte',
  LESS_EQUAL = 'lte',
  IN_LIST = 'in',
  CONTAINS = 'contains',
  REGEX = 'regex',
  RANGE = 'range',
}

export interface FilterRule {
  field: string;
  operator: FilterOperator;
  value: string | number | (string | number)[];
  case_sensitive?: boolean;
}

export interface FilterCondition {
  rules: FilterRule[];
  logic: 'AND' | 'OR';
}

export interface UserFilter {
  id: number;
  name: string;
  phone: string;
  filter_condition: FilterCondition;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface UserFilterCreate {
  name: string;
  phone: string;
  filter_condition: FilterCondition;
  is_active?: boolean;
}

export interface UserFilterUpdate {
  name?: string;
  phone?: string;
  filter_condition?: FilterCondition;
  is_active?: boolean;
}

// Match Log Types
export interface MatchLog {
  id: number;
  filter_id: number;
  item_id: number;
  sent_at: string;
  notification_status: string;
}

// Pagination Types
export interface PaginationMeta {
  page: number;
  per_page: number;
  total: number;
  pages: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  meta: PaginationMeta;
}

// Notification Types
export interface NotificationRequest {
  phone: string;
  message: string;
  item_id?: number;
  filter_id?: number;
}

export interface NotificationResponse {
  success: boolean;
  message_id?: string;
  error?: string;
  timestamp: string;
}

// System Status Types
export interface SystemStatus {
  status: string;
  database_connected: boolean;
  total_items: number;
  total_filters: number;
  total_matches: number;
  uptime: string;
  version: string;
}

// Filter Test Types
export interface FilterTestRequest {
  filter_condition: FilterCondition;
  items?: Item[];
  item_ids?: number[];
}

export interface FilterTestResponse {
  matched_items: Item[];
  total_matches: number;
  filter_condition: FilterCondition;
}

// Form Types
export interface FilterFormData {
  name: string;
  phone: string;
  isActive: boolean;
  rules: FilterRuleFormData[];
  logic: 'AND' | 'OR';
}

export interface FilterRuleFormData {
  id?: string; // For form management
  field: string;
  operator: FilterOperator;
  value: string;
  caseSensitive?: boolean;
}

// UI State Types
export interface LoadingState {
  isLoading: boolean;
  message?: string;
}

export interface ErrorState {
  hasError: boolean;
  message?: string;
  code?: string;
}

// Component Props Types
export interface BaseComponentProps {
  className?: string;
  children?: React.ReactNode;
}

export interface TableColumn<T = any> {
  key: string;
  label: string;
  sortable?: boolean;
  render?: (value: any, item: T) => React.ReactNode;
}

export interface SelectOption {
  value: string;
  label: string;
  disabled?: boolean;
}

// API Hook Types
export interface UseApiOptions {
  enabled?: boolean;
  refetchInterval?: number;
  staleTime?: number;
}

export interface MutationOptions<T = any> {
  onSuccess?: (data: T) => void;
  onError?: (error: Error) => void;
  onSettled?: () => void;
}

// Configuration Types
export interface AppConfig {
  apiUrl: string;
  appName: string;
  version: string;
  features: {
    notifications: boolean;
    testing: boolean;
    analytics: boolean;
  };
}

// Export commonly used unions
export type FilterOperatorType = keyof typeof FilterOperator;
export type FilterLogicType = 'AND' | 'OR';
export type NotificationStatus = 'pending' | 'sent' | 'failed' | 'queued';
export type SortOrder = 'asc' | 'desc';

// Utility types
export type DeepPartial<T> = {
  [P in keyof T]?: T[P] extends object ? DeepPartial<T[P]> : T[P];
};

export type Optional<T, K extends keyof T> = Omit<T, K> & Partial<Pick<T, K>>;

export type RequiredFields<T, K extends keyof T> = T & Required<Pick<T, K>>;