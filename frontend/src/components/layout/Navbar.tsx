import { Link, useLocation, useNavigate } from 'react-router-dom'
import * as DropdownMenu from '@radix-ui/react-dropdown-menu'
import {
    Menu, X, Bell, Settings, LogOut, ChevronDown,
    User, Briefcase, Search, LayoutDashboard,
    BarChart3, GitBranch, Zap, MessageSquare, UserCheck,
    Target, Eye, CheckCircle, AlertCircle, Loader2
} from 'lucide-react'
import { useState } from 'react'
import { useAuthStore } from '@/stores/authStore'
import { useDeveloperProfile, useNotifications, useAuth, useNotificationNavigation } from '@/hooks'
import { Button, Avatar, useToast } from '@/components/ui'
import { cn } from '@/utils'
import { NOTIFICATION_TYPE_ICONS, type NotificationType } from '@/types'

// Helper function to format relative time
const formatRelativeTime = (dateString: string): string => {
    const date = new Date(dateString)
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffSec = Math.floor(diffMs / 1000)
    const diffMin = Math.floor(diffSec / 60)
    const diffHour = Math.floor(diffMin / 60)
    const diffDay = Math.floor(diffHour / 24)
    
    if (diffSec < 60) return 'just now'
    if (diffMin < 60) return `${diffMin} minute${diffMin > 1 ? 's' : ''} ago`
    if (diffHour < 24) return `${diffHour} hour${diffHour > 1 ? 's' : ''} ago`
    if (diffDay < 7) return `${diffDay} day${diffDay > 1 ? 's' : ''} ago`
    
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

// Map notification types to Lucide icons
const getNotificationIcon = (type: NotificationType) => {
    const iconMap: Record<string, typeof UserCheck> = {
        match_found: Target,
        match_summary: BarChart3,
        profile_viewed: Eye,
        analysis_complete: CheckCircle,
        contacted: MessageSquare,
        message_received: MessageSquare,
        developer_interested: UserCheck,
        developer_responded: MessageSquare,
    }
    return iconMap[type] || Bell
}

const getNotificationColor = (type: NotificationType) => {
    const colorMap: Record<string, string> = {
        match_found: 'bg-success/20 text-success',
        match_summary: 'bg-accent/20 text-accent',
        profile_viewed: 'bg-warning/20 text-warning',
        analysis_complete: 'bg-success/20 text-success',
        contacted: 'bg-accent/20 text-accent',
        message_received: 'bg-accent/20 text-accent',
        developer_interested: 'bg-success/20 text-success',
    }
    return colorMap[type] || 'bg-text-muted/20 text-text-muted'
}

export function Navbar() {
    const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
    const [notificationsOpen, setNotificationsOpen] = useState(false)
    const { user, isAuthenticated } = useAuthStore()
    // Use the useAuth hook for logout to ensure proper API call and cleanup
    const { logout, isLoggingOut } = useAuth()
    const location = useLocation()
    const navigate = useNavigate()

    const isDeveloper = user?.user_type === 'developer'
    const isCompany = user?.user_type === 'company'

    // Fetch developer profile for avatar and name
    const { data: developerProfile } = useDeveloperProfile()

    // Use real notifications
    const {
        notifications,
        unreadCount,
        highPriorityCount,
        isLoading: notificationsLoading,
        isConnected,
        markAsRead,
        markAllAsRead,
    } = useNotifications({
        enableWebSocket: true,
        autoFetch: true,
    })

    // Toast notifications for user feedback
    const toast = useToast()

    // Notification navigation with validation
    const { navigateToNotification, isNavigating } = useNotificationNavigation({
        onNavigationStart: () => setNotificationsOpen(false),
        onToast: (message, type) => toast.toast(message, type),
    })

    // Get display name with proper fallbacks
    const getDisplayName = () => {
        if (isDeveloper && developerProfile) {
            return developerProfile.full_name || developerProfile.github_username || user?.first_name || user?.email?.split('@')[0] || 'Developer'
        }
        return user?.first_name || user?.email?.split('@')[0] || 'User'
    }

    // Get avatar URL
    const getAvatarUrl = () => {
        if (isDeveloper && developerProfile?.github_avatar_url) {
            return developerProfile.github_avatar_url
        }
        return null
    }

    // Get recent notifications (max 5 for dropdown)
    const recentNotifications = notifications.slice(0, 5)

    // Logout handler - uses the useAuth hook which properly calls the API
    const handleLogout = () => {
        if (isLoggingOut) return // Prevent double-clicks
        logout() // This calls the API to blacklist tokens, clears cache, and navigates
    }

    const handleNotificationClick = async (notification: typeof notifications[0]) => {
        if (isNavigating) return
        await navigateToNotification(notification)
    }

    const handleMarkAllRead = async () => {
        await markAllAsRead()
    }

    const developerLinks = [
        { to: '/developer/profile', label: 'Profile', icon: User },
        { to: '/developer/repositories', label: 'Repositories', icon: GitBranch },
        { to: '/developer/matches', label: 'Matches', icon: Briefcase },
        { to: '/developer/insights', label: 'Insights', icon: BarChart3 },
    ]

    const companyLinks = [
        { to: '/company/dashboard', label: 'Dashboard', icon: LayoutDashboard },
        { to: '/company/jobs', label: 'Jobs', icon: Briefcase },
        { to: '/company/search', label: 'Search', icon: Search },
    ]

    const navLinks = isDeveloper ? developerLinks : isCompany ? companyLinks : []

    return (
        <nav className="sticky top-0 z-40 w-full border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                <div className="flex h-16 items-center justify-between">
                    {/* Logo */}
                    <Link to={isAuthenticated ? (isDeveloper ? '/developer/profile' : '/company/dashboard') : '/'} className="flex items-center gap-2">
                        <div className="h-8 w-8 bg-accent rounded-lg flex items-center justify-center">
                            <Zap className="h-5 w-5 text-white" />
                        </div>
                        <span className="text-h4 font-bold text-text-primary">RepoRecruit</span>
                    </Link>

                    {/* Desktop Nav Links */}
                    {isAuthenticated && (
                        <div className="hidden md:flex items-center gap-1">
                            {navLinks.map(({ to, label, icon: Icon }) => (
                                <Link
                                    key={to}
                                    to={to}
                                    className={cn(
                                        'flex items-center gap-2 px-4 py-2 rounded-lg text-body-sm font-medium transition-colors',
                                        location.pathname === to
                                            ? 'bg-accent/10 text-accent'
                                            : 'text-text-secondary hover:text-text-primary hover:bg-white/5'
                                    )}
                                >
                                    <Icon className="h-4 w-4" />
                                    {label}
                                </Link>
                            ))}
                        </div>
                    )}

                    {/* Right Side */}
                    <div className="flex items-center gap-4">
                        {isAuthenticated ? (
                            <>
                                {/* Post Job CTA for companies */}
                                {isCompany && (
                                    <Link to="/company/jobs/new" className="hidden sm:block">
                                        <Button size="sm">Post Job</Button>
                                    </Link>
                                )}

                                {/* Messages - Quick link to conversations */}
                                <Link 
                                    to={isDeveloper ? '/developer/conversations' : '/company/conversations'}
                                    className="p-2 rounded-lg text-text-muted hover:text-text-primary hover:bg-white/5 transition-colors relative"
                                    title="Conversations"
                                >
                                    <MessageSquare className="h-5 w-5" />
                                </Link>

                                {/* Notifications */}
                                <DropdownMenu.Root open={notificationsOpen} onOpenChange={setNotificationsOpen}>
                                    <DropdownMenu.Trigger asChild>
                                        <button className="p-2 rounded-lg text-text-muted hover:text-text-primary hover:bg-white/5 transition-colors relative">
                                            <Bell className="h-5 w-5" />
                                            {unreadCount > 0 && (
                                                <span className={cn(
                                                    "absolute top-1 right-1 h-4 w-4 rounded-full text-[10px] font-bold flex items-center justify-center text-white",
                                                    highPriorityCount > 0 ? "bg-danger" : "bg-accent"
                                                )}>
                                                    {unreadCount > 9 ? '9+' : unreadCount}
                                                </span>
                                            )}
                                            {/* WebSocket connection indicator */}
                                            {isConnected && (
                                                <span className="absolute bottom-1 right-1 h-2 w-2 bg-success rounded-full" />
                                            )}
                                        </button>
                                    </DropdownMenu.Trigger>

                                    <DropdownMenu.Portal>
                                        <DropdownMenu.Content
                                            className="w-80 bg-background-surface border border-border rounded-xl p-2 shadow-xl animate-fade-in z-50"
                                            sideOffset={8}
                                            align="end"
                                        >
                                            <div className="px-3 py-2 border-b border-border mb-2 flex items-center justify-between">
                                                <div className="flex items-center gap-2">
                                                    <h3 className="font-medium text-text-primary">Notifications</h3>
                                                    {notificationsLoading && (
                                                        <Loader2 className="h-3 w-3 animate-spin text-text-muted" />
                                                    )}
                                                </div>
                                                {unreadCount > 0 && (
                                                    <button 
                                                        className="text-caption text-accent hover:underline"
                                                        onClick={handleMarkAllRead}
                                                    >
                                                        Mark all read
                                                    </button>
                                                )}
                                            </div>

                                            {recentNotifications.length > 0 ? (
                                                <div className="space-y-1 max-h-80 overflow-y-auto">
                                                    {recentNotifications.map((notification) => {
                                                        const Icon = getNotificationIcon(notification.notification_type)
                                                        const colorClass = getNotificationColor(notification.notification_type)
                                                        
                                                        return (
                                                            <DropdownMenu.Item
                                                                key={notification.id}
                                                                className={cn(
                                                                    "flex items-start gap-3 px-3 py-2 rounded-lg transition-colors outline-none cursor-pointer",
                                                                    notification.is_read ? "opacity-60 hover:opacity-80" : "bg-accent/5",
                                                                    notification.priority === 'urgent' && !notification.is_read && "border-l-2 border-danger"
                                                                )}
                                                                onClick={() => handleNotificationClick(notification)}
                                                            >
                                                                <div className={cn(
                                                                    "h-8 w-8 rounded-full flex items-center justify-center shrink-0",
                                                                    colorClass
                                                                )}>
                                                                    <Icon className="h-4 w-4" />
                                                                </div>
                                                                <div className="flex-1 min-w-0">
                                                                    <p className="text-body-sm font-medium text-text-primary truncate">
                                                                        {notification.title}
                                                                    </p>
                                                                    <p className="text-caption text-text-muted line-clamp-2">
                                                                        {notification.body}
                                                                    </p>
                                                                    <p className="text-caption text-text-muted mt-0.5">
                                                                        {formatRelativeTime(notification.created_at)}
                                                                    </p>
                                                                </div>
                                                                {!notification.is_read && (
                                                                    <div className={cn(
                                                                        "h-2 w-2 rounded-full shrink-0 mt-2",
                                                                        notification.priority === 'urgent' ? 'bg-danger' : 'bg-accent'
                                                                    )} />
                                                                )}
                                                            </DropdownMenu.Item>
                                                        )
                                                    })}
                                                </div>
                                            ) : notificationsLoading ? (
                                                <div className="py-8 text-center text-text-muted">
                                                    <Loader2 className="h-8 w-8 mx-auto mb-2 animate-spin opacity-50" />
                                                    <p>Loading notifications...</p>
                                                </div>
                                            ) : (
                                                <div className="py-8 text-center text-text-muted">
                                                    <Bell className="h-8 w-8 mx-auto mb-2 opacity-50" />
                                                    <p>No notifications yet</p>
                                                </div>
                                            )}

                                            <DropdownMenu.Separator className="h-px bg-border my-2" />

                                            <DropdownMenu.Item asChild>
                                                <Link
                                                    to="/notifications"
                                                    className="w-full text-center py-2 text-body-sm text-accent hover:underline outline-none cursor-pointer block"
                                                    onClick={() => setNotificationsOpen(false)}
                                                >
                                                    View all notifications
                                                </Link>
                                            </DropdownMenu.Item>
                                        </DropdownMenu.Content>
                                    </DropdownMenu.Portal>
                                </DropdownMenu.Root>

                                {/* User Menu */}
                                <DropdownMenu.Root>
                                    <DropdownMenu.Trigger asChild>
                                        <button className="flex items-center gap-2 p-1 rounded-lg hover:bg-white/5 transition-colors">
                                            <Avatar
                                                src={getAvatarUrl()}
                                                fallback={getDisplayName()}
                                                size="sm"
                                            />
                                            <ChevronDown className="h-4 w-4 text-text-muted hidden sm:block" />
                                        </button>
                                    </DropdownMenu.Trigger>

                                    <DropdownMenu.Portal>
                                        <DropdownMenu.Content
                                            className="min-w-[200px] bg-background-surface border border-border rounded-xl p-1 shadow-xl animate-fade-in z-50"
                                            sideOffset={8}
                                            align="end"
                                        >
                                            <div className="px-3 py-2 border-b border-border mb-1">
                                                <p className="text-body-sm font-medium text-text-primary">
                                                    {getDisplayName()}
                                                </p>
                                                <p className="text-caption text-text-muted truncate">
                                                    {user?.email}
                                                </p>
                                            </div>

                                            <DropdownMenu.Item asChild>
                                                <Link
                                                    to={isDeveloper ? '/developer/settings' : '/company/settings'}
                                                    className="flex items-center gap-2 px-3 py-2 rounded-lg text-text-secondary hover:text-text-primary hover:bg-white/5 transition-colors outline-none cursor-pointer"
                                                >
                                                    <Settings className="h-4 w-4" />
                                                    Settings
                                                </Link>
                                            </DropdownMenu.Item>

                                            <DropdownMenu.Separator className="h-px bg-border my-1" />

                                            <DropdownMenu.Item
                                                className="flex items-center gap-2 px-3 py-2 rounded-lg text-danger hover:bg-danger/10 transition-colors outline-none cursor-pointer"
                                                onClick={handleLogout}
                                            >
                                                <LogOut className="h-4 w-4" />
                                                Log out
                                            </DropdownMenu.Item>
                                        </DropdownMenu.Content>
                                    </DropdownMenu.Portal>
                                </DropdownMenu.Root>
                            </>
                        ) : (
                            <>
                                <Link to="/login">
                                    <Button variant="ghost" size="sm">Log in</Button>
                                </Link>
                                <Link to="/register">
                                    <Button size="sm">Get Started</Button>
                                </Link>
                            </>
                        )}

                        {/* Mobile menu button */}
                        <button
                            className="md:hidden p-2 rounded-lg text-text-muted hover:text-text-primary hover:bg-white/5 transition-colors"
                            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                        >
                            {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
                        </button>
                    </div>
                </div>

                {/* Mobile Menu */}
                {mobileMenuOpen && isAuthenticated && (
                    <div className="md:hidden py-4 border-t border-border animate-fade-in">
                        <div className="flex flex-col gap-1">
                            {navLinks.map(({ to, label, icon: Icon }) => (
                                <Link
                                    key={to}
                                    to={to}
                                    onClick={() => setMobileMenuOpen(false)}
                                    className={cn(
                                        'flex items-center gap-3 px-4 py-3 rounded-lg text-body font-medium transition-colors',
                                        location.pathname === to
                                            ? 'bg-accent/10 text-accent'
                                            : 'text-text-secondary hover:text-text-primary hover:bg-white/5'
                                    )}
                                >
                                    <Icon className="h-5 w-5" />
                                    {label}
                                </Link>
                            ))}
                            {isCompany && (
                                <Link
                                    to="/company/jobs/new"
                                    onClick={() => setMobileMenuOpen(false)}
                                    className="mt-2"
                                >
                                    <Button className="w-full">Post Job</Button>
                                </Link>
                            )}
                        </div>
                    </div>
                )}
            </div>
        </nav >
    )
}
