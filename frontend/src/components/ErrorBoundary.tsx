import React, { Component, ErrorInfo, ReactNode } from 'react'
import { Card, Button } from '@/components/ui'
import { AlertTriangle, RefreshCw } from 'lucide-react'

interface Props {
    children: ReactNode
    fallback?: ReactNode
}

interface State {
    hasError: boolean
    error: Error | null
}

// Helper to get user-friendly error message
const getUserFriendlyMessage = (error: Error | null): string => {
    if (!error) return 'An unexpected error occurred.'
    
    const message = error.message.toLowerCase()
    
    // Network errors
    if (message.includes('network error') || message.includes('failed to fetch')) {
        return 'Unable to connect to the server. Please check your internet connection and try again.'
    }
    
    // Server errors (500)
    if (message.includes('status code 500') || message.includes('server error')) {
        return 'The server encountered an error. Please try again later or contact support if the problem persists.'
    }
    
    // Timeout errors
    if (message.includes('timeout')) {
        return 'The request timed out. Please try again.'
    }
    
    // Authentication errors
    if (message.includes('401') || message.includes('unauthorized')) {
        return 'Your session may have expired. Please log in again.'
    }
    
    // Generic axios/request errors
    if (message.includes('request failed')) {
        return 'Failed to complete the request. Please try again.'
    }
    
    // Return original message for other errors, but make it friendlier
    return error.message || 'An unexpected error occurred.'
}

export class ErrorBoundary extends Component<Props, State> {
    public state: State = {
        hasError: false,
        error: null,
    }

    public static getDerivedStateFromError(error: Error): State {
        return { hasError: true, error }
    }

    public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
        console.error('ErrorBoundary caught an error:', error, errorInfo)
    }

    private handleReset = () => {
        this.setState({ hasError: false, error: null })
    }

    public render() {
        if (this.state.hasError) {
            if (this.props.fallback) {
                return this.props.fallback
            }

            return (
                <div className="min-h-[400px] flex items-center justify-center p-8">
                    <Card className="max-w-md text-center p-8">
                        <div className="h-16 w-16 bg-danger/10 rounded-full flex items-center justify-center mx-auto mb-4">
                            <AlertTriangle className="h-8 w-8 text-danger" />
                        </div>
                        <h2 className="text-h3 mb-2">Something went wrong</h2>
                        <p className="text-text-secondary mb-4">
                            An error occurred while rendering this page.
                        </p>
                        {this.state.error && (
                            <p className="text-body-sm text-text-muted mb-4 bg-background-surface p-2 rounded">
                                {getUserFriendlyMessage(this.state.error)}
                            </p>
                        )}
                        <Button onClick={this.handleReset}>
                            <RefreshCw className="h-4 w-4 mr-2" />
                            Try Again
                        </Button>
                    </Card>
                </div>
            )
        }

        return this.props.children
    }
}
