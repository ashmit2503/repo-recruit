import { Outlet, Link, useLocation } from 'react-router-dom'
import { Zap } from 'lucide-react'
import { Button } from '@/components/ui'
import { useAuthStore } from '@/stores/authStore'

export function PublicLayout() {
    const location = useLocation()
    const { isAuthenticated, user } = useAuthStore()
    const isLandingPage = location.pathname === '/'

    return (
        <div className="min-h-screen bg-background flex flex-col">
            {/* Simple header for public pages */}
            <header className="border-b border-border">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div className="flex h-16 items-center justify-between">
                        <Link to="/" className="flex items-center gap-2">
                            <div className="h-8 w-8 bg-accent rounded-lg flex items-center justify-center">
                                <Zap className="h-5 w-5 text-white" />
                            </div>
                            <span className="text-h4 font-bold text-text-primary">RepoRecruit</span>
                        </Link>

                        {/* Show navigation on landing page */}
                        {isLandingPage && (
                            <div className="flex items-center gap-4">
                                {isAuthenticated ? (
                                    <Link to={user?.user_type === 'developer' ? '/developer/profile' : '/company/dashboard'}>
                                        <Button>Go to Dashboard</Button>
                                    </Link>
                                ) : (
                                    <>
                                        <Link to="/login">
                                            <Button variant="ghost">Log in</Button>
                                        </Link>
                                        <Link to="/register">
                                            <Button>Get Started</Button>
                                        </Link>
                                    </>
                                )}
                            </div>
                        )}
                    </div>
                </div>
            </header>

            <main className="flex-1">
                <Outlet />
            </main>
        </div>
    )
}
