export interface User {
  id: number
  username: string
  real_name: string
  role: 'admin' | 'annotator'
  is_active: boolean
}

export interface AuthToken {
  access_token: string
  token_type: string
  user: User
}

export interface SourceData {
  source_data_id: number
  title: string
  json_data: Record<string, any>
  pdf_url?: string
  record_id?: number
}

export interface AnnotationRecord {
  id: number
  status: 'draft' | 'pending' | 'passed' | 'rejected' | 'revised_passed'
  revision_count: number
  submitted_at?: string
}

export interface AnnotationHistory {
  record_id: number
  source_data_id: number
  title: string
  status: string
  created_at: string
  submitted_at?: string
  revision_count: number
}

export interface DashboardSummary {
  total_source_data: number
  total_annotated: number
  pending_count: number
  annotating_count: number
  annotation_rate: number
}

export interface UserStatistics {
  user_id: number
  username: string
  real_name: string
  total_annotated: number
  passed: number
  rejected: number
  revised_passed: number
}
