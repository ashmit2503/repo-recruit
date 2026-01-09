import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Github, Mail, Lock, Eye, EyeOff, Zap, AlertCircle } from 'lucide-react'
import { Button, Input, Card } from '@/components/ui'
import { useAuth } from '@/hooks'
import { authApi } from '@/api'

const loginSchema = z.object({
    email: z.string().email('Enter a valid email'),
    password: z.string().min(1, 'Password is required'),
})

type LoginForm = z.infer<typeof loginSchema>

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
        // Handle field-specific errors
        const fieldErrors = Object.entries(data)
            .filter(([key]) => key !== 'detail' && key !== 'error')
            .map(([key, value]) => {
                const errorMsg = Array.isArray(value) ? value.join(', ') : value
                return `${key}: ${errorMsg}`
            })
        if (fieldErrors.length > 0) return fieldErrors.join('. ')
    }

    // Fallback to error message
    if (apiError.message) return apiError.message
    return 'An unexpected error occurred. Please try again.'
}

export default function Login() {
    const [showPassword, setShowPassword] = useState(false)
    const { login, isLoggingIn, loginError } = useAuth()

    const {
        register,
        handleSubmit,
        formState: { errors },
    } = useForm<LoginForm>({
        resolver: zodResolver(loginSchema),
    })

    const onSubmit = (data: LoginForm) => {
        login(data)
    }

    const handleGitHubLogin = async () => {
        try {
            const { authorization_url } = await authApi.getGitHubAuthUrl()
            window.location.href = authorization_url
        } catch (error) {
            console.error('Failed to get GitHub auth URL:', error)
        }
    }

    const errorMessage = getErrorMessage(loginError)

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
                        Get Hired for Your <span className="text-gradient">Code</span>
                    </h1>
                    <p className="text-body-lg text-text-secondary mb-8">
                        Connect your GitHub and let companies discover your real skills through
                        AI-powered code analysis—not resume keywords.
                    </p>
                    <div className="space-y-4">
                        <div className="flex items-center gap-3">
                            <div className="h-10 w-10 bg-accent/20 rounded-lg flex items-center justify-center">
                                <Github className="h-5 w-5 text-accent" />
                            </div>
                            <p className="text-text-secondary">Analyze public repositories automatically</p>
                        </div>
                        <div className="flex items-center gap-3">
                            <div className="h-10 w-10 bg-success/20 rounded-lg flex items-center justify-center">
                                <span className="text-success text-lg">✓</span>
                            </div>
                            <p className="text-text-secondary">Get verified skill badges</p>
                        </div>
                        <div className="flex items-center gap-3">
                            <div className="h-10 w-10 bg-warning/20 rounded-lg flex items-center justify-center">
                                <span className="text-warning text-lg">⚡</span>
                            </div>
                            <p className="text-text-secondary">Match with relevant opportunities</p>
                        </div>
                    </div>
                </div>
            </div>

            {/* Right side - Form */}
            <div className="w-full lg:w-1/2 flex items-center justify-center p-8">
                <Card className="w-full max-w-md" hover={false}>
                    <div className="text-center mb-8">
                        <h2 className="text-h2 mb-2">Welcome back</h2>
                        <p className="text-text-secondary">Sign in to your RepoRecruit account</p>
                    </div>

                    {errorMessage && (
                        <div className="mb-6 p-4 bg-danger/10 border border-danger/30 rounded-lg flex items-start gap-3">
                            <AlertCircle className="h-5 w-5 text-danger flex-shrink-0 mt-0.5" />
                            <div className="text-danger text-body-sm">{errorMessage}</div>
                        </div>
                    )}

                    <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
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

                        <div className="flex items-center justify-between">
                            <label className="flex items-center gap-2 cursor-pointer">
                                <input type="checkbox" className="rounded border-border bg-background-surface" />
                                <span className="text-body-sm text-text-secondary">Remember me</span>
                            </label>
                            <span className="text-body-sm text-text-muted cursor-not-allowed" title="Coming soon">
                                Forgot password?
                            </span>
                        </div>

                        <Button type="submit" className="w-full" isLoading={isLoggingIn}>
                            Sign In
                        </Button>
                    </form>

                    <div className="relative my-6">
                        <div className="absolute inset-0 flex items-center">
                            <div className="w-full border-t border-border" />
                        </div>
                        <div className="relative flex justify-center text-body-sm">
                            <span className="bg-background-surface px-4 text-text-muted">or continue with</span>
                        </div>
                    </div>

                    <Button
                        type="button"
                        variant="secondary"
                        className="w-full"
                        onClick={handleGitHubLogin}
                    >
                        <Github className="h-5 w-5" />
                        Sign in with GitHub
                    </Button>

                    <p className="mt-6 text-center text-body-sm text-text-secondary">
                        Don't have an account?{' '}
                        <Link to="/register" className="text-accent hover:underline font-medium">
                            Sign up
                        </Link>
                    </p>
                </Card>
            </div>
        </div>
    )
}
