// User types
export interface User {
    id: number
    email: string
    user_type: 'developer' | 'company'
    first_name: string
    last_name: string
    is_email_verified: boolean
    created_at: string
}

export interface AuthResponse {
    access: string
    refresh: string
    user: User
    access_expiry?: number  // Unix timestamp when access token expires
    message?: string
}

export interface LoginCredentials {
    email: string
    password: string
}

export interface RegisterData {
    email: string
    password: string
    password_confirm: string
    user_type: 'developer' | 'company'
    first_name?: string
    last_name?: string
    // Optional company fields provided at registration (company can fill more later)
    company_name?: string
    company_website?: string
    company_industry?: string
}
