import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Github, Mail, Lock, Eye, EyeOff, User, Building2, Zap, AlertCircle, CheckCircle } from 'lucide-react'
import { Button, Input, Card } from '@/components/ui'
import { useAuth } from '@/hooks'
import { authApi } from '@/api'
import { cn } from '@/utils'
import { RegisterData } from '@/types'

const registerSchema = z.object({
    email: z.string().email('Enter a valid email'),
    password: z.string().min(8, 'Password must be at least 8 characters'),
    password_confirm: z.string(),
    first_name: z.string().optional(),
    last_name: z.string().optional(),
    company_name: z.string().optional(),
    company_website: z.string().optional().or(z.literal('')),
    company_industry: z.string().optional(),
}).refine(data => data.password === data.password_confirm, {
    message: "Passwords don't match",
    path: ['password_confirm'],
})

type RegisterForm = z.infer<typeof registerSchema>

// API Error type for better type safety
interface ApiError {
    response?: {
        status?: number
        data?: {
            detail?: string
            error?: string
            message?: string
            non_field_errors?: string | string[]
            [key: string]: unknown
        }
    }
    message?: string
}

// Helper to extract error message from API error
const getErrorMessage = (error: unknown): string => {
    if (!error) return ''
    const apiError = error as ApiError

    // Check for network errors
    if (!apiError.response) {
        if (apiError.message?.includes('Network Error')) {
            return 'Unable to connect to server. Please check your internet connection.'
        }
        return apiError.message || 'An unexpected error occurred. Please try again.'
    }

    // Handle 500 errors specifically
    if (apiError.response.status && apiError.response.status >= 500) {
        return 'Server error. Please try again later or contact support if the problem persists.'
    }

    // Check for axios response data
    const data = apiError.response?.data
    if (data) {
        // Handle different error response formats
        if (typeof data === 'string') return data
        if (data.detail) return data.detail
        if (data.error) return data.error
        if (data.message) return data.message
        if (data.non_field_errors) {
            return Array.isArray(data.non_field_errors)
                ? data.non_field_errors.join('. ')
                : data.non_field_errors
        }
        // Handle field-specific errors (like email already exists)
        const fieldErrors = Object.entries(data)
            .filter(([key]) => key !== 'detail' && key !== 'error')
            .map(([key, value]) => {
                const errorMsg = Array.isArray(value) ? value.join(', ') : value
                // Format field names nicely
                const fieldName = key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())
                return `${fieldName}: ${errorMsg}`
            })
        if (fieldErrors.length > 0) return fieldErrors.join('. ')
    }

    // Fallback to error message
    if (apiError.message) return apiError.message
    return 'An unexpected error occurred. Please try again.'
}

export default function Register() {
    const [showPassword, setShowPassword] = useState(false)
    const [userType, setUserType] = useState<'developer' | 'company'>('developer')
    const { register: registerUser, isRegistering, registerError } = useAuth()

    const {
        register,
        handleSubmit,
        setError,
        formState: { errors },
    } = useForm<RegisterForm>({
        resolver: zodResolver(registerSchema),
    })

    const onSubmit = (data: RegisterForm) => {
        // If registering as a company, require the company name (essential only)
        if (userType === 'company' && (!data.company_name || data.company_name.trim() === '')) {
            setError('company_name', { type: 'required', message: 'Company name is required' })
            return
        }

        // Build payload, only include company fields if provided
        const payload: RegisterData = {
            email: data.email,
            password: data.password,
            password_confirm: data.password_confirm,
            user_type: userType,
            first_name: data.first_name,
            last_name: data.last_name,
        }

        if (userType === 'company') {
            if (data.company_name) payload.company_name = data.company_name
            if (data.company_website) payload.company_website = data.company_website
            if (data.company_industry) payload.company_industry = data.company_industry
        }

        registerUser(payload)
    }

    const handleGitHubSignup = async () => {
        try {
            const { authorization_url } = await authApi.getGitHubAuthUrl()
            window.location.href = authorization_url
        } catch (error) {
            console.error('Failed to get GitHub auth URL:', error)
        }
    }

    const errorMessage = getErrorMessage(registerError)

    return (
        <div className="min-h-screen flex">
            {/* Left side - Branding */}
            <div className="hidden lg:flex lg:w-1/2 bg-background-surface items-center justify-center p-12">
                <div className="max-w-lg">
                    <div className="flex items-center gap-3 mb-8">
                        <div className="h-12 w-12 bg-accent rounded-xl flex items-center justify-center">
                            <Zap className="h-7 w-7 text-white" />
                        </div>
                        <span className="text-h2 font-bold">RepoRecruit</span>
                    </div>
                    <h1 className="text-display mb-4">
                        Join the <span className="text-gradient">Future</span> of Tech Hiring
                    </h1>
                    <p className="text-body-lg text-text-secondary mb-8">
                        Whether you're a developer looking for your next role or a company seeking talent—RepoRecruit
                        matches you based on real skills, not resumes.
                    </p>

                    {/* Benefits list */}
                    <div className="space-y-4">
                        <div className="flex items-center gap-3">
                            <div className="h-10 w-10 bg-success/20 rounded-lg flex items-center justify-center">
                                <CheckCircle className="h-5 w-5 text-success" />
                            </div>
                            <p className="text-text-secondary">Free to sign up and use</p>
                        </div>
                        <div className="flex items-center gap-3">
                            <div className="h-10 w-10 bg-success/20 rounded-lg flex items-center justify-center">
                                <CheckCircle className="h-5 w-5 text-success" />
                            </div>
                            <p className="text-text-secondary">AI-powered skill analysis</p>
                        </div>
                        <div className="flex items-center gap-3">
                            <div className="h-10 w-10 bg-success/20 rounded-lg flex items-center justify-center">
                                <CheckCircle className="h-5 w-5 text-success" />
                            </div>
                            <p className="text-text-secondary">Smart job matching</p>
                        </div>
                    </div>
                </div>
            </div>

            {/* Right side - Form */}
            <div className="w-full lg:w-1/2 flex items-center justify-center p-8">
                <Card className="w-full max-w-md" hover={false}>
                    <div className="text-center mb-6">
                        <h2 className="text-h2 mb-2">Create an account</h2>
                        <p className="text-text-secondary">Get started with RepoRecruit</p>
                    </div>

                    {/* User type toggle */}
                    <div className="flex gap-2 mb-6">
                        <button
                            type="button"
                            onClick={() => setUserType('developer')}
                            className={cn(
                                'flex-1 flex items-center justify-center gap-2 py-3 px-4 rounded-lg border transition-all',
                                userType === 'developer'
                                    ? 'border-accent bg-accent/10 text-accent'
                                    : 'border-border text-text-secondary hover:border-border-hover'
                            )}
                        >
                            <User className="h-5 w-5" />
                            Developer
                        </button>
                        <button
                            type="button"
                            onClick={() => setUserType('company')}
                            className={cn(
                                'flex-1 flex items-center justify-center gap-2 py-3 px-4 rounded-lg border transition-all',
                                userType === 'company'
                                    ? 'border-accent bg-accent/10 text-accent'
                                    : 'border-border text-text-secondary hover:border-border-hover'
                            )}
                        >
                            <Building2 className="h-5 w-5" />
                            Company
                        </button>
                    </div>

                    {errorMessage && (
                        <div className="mb-6 p-4 bg-danger/10 border border-danger/30 rounded-lg flex items-start gap-3">
                            <AlertCircle className="h-5 w-5 text-danger flex-shrink-0 mt-0.5" />
                            <div className="text-danger text-body-sm">{errorMessage}</div>
                        </div>
                    )}

                    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
                        <div className="relative">
                            <Mail className="absolute left-4 top-1/2 -translate-y-1/2 h-5 w-5 text-text-muted" />
                            <Input
                                type="email"
                                placeholder="Email address"
                                className="pl-12"
                                error={errors.email?.message}
                                {...register('email')}
                            />
                        </div>

                        <div className="relative">
                            <Lock className="absolute left-4 top-1/2 -translate-y-1/2 h-5 w-5 text-text-muted" />
                            <Input
                                type={showPassword ? 'text' : 'password'}
                                placeholder="Password"
                                className="pl-12 pr-12"
                                error={errors.password?.message}
                                {...register('password')}
                            />
                            <button
                                type="button"
                                onClick={() => setShowPassword(!showPassword)}
                                className="absolute right-4 top-1/2 -translate-y-1/2 text-text-muted hover:text-text-primary"
                            >
                                {showPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
                            </button>
                        </div>

                        <div className="relative">
                            <Lock className="absolute left-4 top-1/2 -translate-y-1/2 h-5 w-5 text-text-muted" />
                            <Input
                                type={showPassword ? 'text' : 'password'}
                                placeholder="Confirm password"
                                className="pl-12"
                                error={errors.password_confirm?.message}
                                {...register('password_confirm')}
                            />
                        </div>

                        {userType === 'company' && (
                            <div className="space-y-3 pt-2">
                                <div className="text-body-sm text-text-muted font-medium mb-2">Company Details</div>
                                <Input
                                    placeholder="Company name *"
                                    className="w-full"
                                    error={errors.company_name?.message}
                                    {...register('company_name')}
                                />

                                <Input
                                    placeholder="Website (optional)"
                                    className="w-full"
                                    error={errors.company_website?.message}
                                    {...register('company_website')}
                                />

                                <Input
                                    placeholder="Industry (optional)"
                                    className="w-full"
                                    {...register('company_industry')}
                                />
                            </div>
                        )}

                        <label className="flex items-start gap-2 cursor-pointer pt-2">
                            <input type="checkbox" className="mt-1 rounded border-border bg-background-surface" required />
                            <span className="text-body-sm text-text-secondary">
                                I agree to the{' '}
                                <span className="text-accent hover:underline cursor-pointer">Terms of Service</span>
                                {' '}and{' '}
                                <span className="text-accent hover:underline cursor-pointer">Privacy Policy</span>
                            </span>
                        </label>

                        <Button type="submit" className="w-full" isLoading={isRegistering}>
                            Create Account
                        </Button>
                    </form>

                    {userType === 'developer' && (
                        <>
                            <div className="relative my-6">
                                <div className="absolute inset-0 flex items-center">
                                    <div className="w-full border-t border-border" />
                                </div>
                                <div className="relative flex justify-center text-body-sm">
                                    <span className="bg-background-surface px-4 text-text-muted">or sign up with</span>
                                </div>
                            </div>

                            <Button
                                type="button"
                                variant="secondary"
                                className="w-full"
                                onClick={handleGitHubSignup}
                            >
                                <Github className="h-5 w-5" />
                                Continue with GitHub
                            </Button>
                        </>
                    )}

                    <p className="mt-6 text-center text-body-sm text-text-secondary">
                        Already have an account?{' '}
                        <Link to="/login" className="text-accent hover:underline font-medium">
                            Sign in
                        </Link>
                    </p>
                </Card>
            </div>
        </div>
    )
}
