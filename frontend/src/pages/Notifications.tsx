/**
 * Notifications page - displays all user notifications with filtering and management.
 */

import { useState, useEffect } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { 
    Bell, Check, CheckCheck, Trash2, Filter, Search,
    ChevronDown, Loader2, AlertCircle, Settings,
    RefreshCw, Archive, Target, Eye, MessageSquare,
    UserCheck, BarChart3, Briefcase, Calendar, ExternalLink
} from 'lucide-react'
import { useNotifications, useNotificationNavigation } from '@/hooks'
import { Button, Input, useToast } from '@/components/ui'
import { cn } from '@/utils'
import type { Notification, NotificationType, NotificationPriority } from '@/types'

// Date formatting helpers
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
    
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

const formatMonthYear = (date: Date): string => {
    return date.toLocaleDateString('en-US', { month: 'long', year: 'numeric' })
}

// Icon mapping for notification types
const getNotificationIcon = (type: NotificationType) => {
    const iconMap: Record<string, typeof Bell> = {
        match_found: Target,
        match_summary: BarChart3,
        profile_viewed: Eye,
        analysis_complete: Check,
        contacted: MessageSquare,
        message_received: MessageSquare,
        developer_interested: UserCheck,
        job_posted: Briefcase,
        interview_scheduled: Calendar,
    }
    return iconMap[type] || Bell
}

const getNotificationColor = (type: NotificationType, priority: NotificationPriority) => {
    if (priority === 'urgent') return 'bg-danger/20 text-danger border-danger/30'
    if (priority === 'high') return 'bg-warning/20 text-warning border-warning/30'
    
    const colorMap: Record<string, string> = {
        match_found: 'bg-success/20 text-success border-success/30',
        profile_viewed: 'bg-warning/20 text-warning border-warning/30',
        contacted: 'bg-accent/20 text-accent border-accent/30',
        analysis_complete: 'bg-success/20 text-success border-success/30',
    }
    return colorMap[type] || 'bg-text-muted/20 text-text-muted border-border'
}

const NOTIFICATION_TYPE_OPTIONS: { value: string; label: string }[] = [
    { value: '', label: 'All Types' },
    { value: 'match_found', label: 'Job Matches' },
    { value: 'profile_viewed', label: 'Profile Views' },
    { value: 'contacted', label: 'Company Contact' },
    { value: 'analysis_complete', label: 'Analysis Complete' },
    { value: 'match_summary', label: 'Match Summary' },
]

const PRIORITY_OPTIONS: { value: string; label: string }[] = [
    { value: '', label: 'All Priorities' },
    { value: 'urgent', label: 'Urgent' },
    { value: 'high', label: 'High' },
    { value: 'normal', label: 'Normal' },
    { value: 'low', label: 'Low' },
]

export default function NotificationsPage() {
    const [searchParams] = useSearchParams()
    const highlightId = searchParams.get('highlight') ? parseInt(searchParams.get('highlight')!) : null
    
    const {
        notifications,
        unreadCount,
        isLoading,
        isConnected,
        fetchNotifications,
        fetchMore,
        markAsRead,
        markAllAsRead,
        archiveNotification,
        dismissNotification,
        clearReadNotifications,
    } = useNotifications({ enableWebSocket: true, autoFetch: true })

    // Toast for user feedback
    const toast = useToast()

    // Use navigation hook for notification clicks
    const { navigateToNotification, hasValidAction, isNavigating } = useNotificationNavigation({
        onToast: (message, type) => toast.toast(message, type),
    })


    const [searchQuery, setSearchQuery] = useState('')
    const [typeFilter, setTypeFilter] = useState('')
    const [priorityFilter, setPriorityFilter] = useState('')
    const [showUnreadOnly, setShowUnreadOnly] = useState(false)
    const [selectedNotifications, setSelectedNotifications] = useState<Set<number>>(new Set())

    // Scroll to highlighted notification when page loads with highlight param
    useEffect(() => {
        if (highlightId && notifications.length > 0) {
            const element = document.getElementById(`notification-${highlightId}`)
            if (element) {
                element.scrollIntoView({ behavior: 'smooth', block: 'center' })
            }
        }
    }, [highlightId, notifications])

    // Filter notifications
    const filteredNotifications = notifications.filter((notification) => {
        if (showUnreadOnly && notification.is_read) return false
        if (typeFilter && notification.notification_type !== typeFilter) return false
        if (priorityFilter && notification.priority !== priorityFilter) return false
        if (searchQuery) {
            const query = searchQuery.toLowerCase()
            return (
                notification.title.toLowerCase().includes(query) ||
                notification.body.toLowerCase().includes(query)
            )
        }
        return true
    })

    // Group notifications by date
    const groupedNotifications = filteredNotifications.reduce<Record<string, Notification[]>>((groups, notification) => {
        const date = new Date(notification.created_at)
        const today = new Date()
        const yesterday = new Date()
        yesterday.setDate(yesterday.getDate() - 1)
        const lastWeek = new Date()
        lastWeek.setDate(lastWeek.getDate() - 7)

        let groupKey: string
        if (date.toDateString() === today.toDateString()) {
            groupKey = 'Today'
        } else if (date.toDateString() === yesterday.toDateString()) {
            groupKey = 'Yesterday'
        } else if (date > lastWeek) {
            groupKey = 'This Week'
        } else {
            groupKey = formatMonthYear(date)
        }

        if (!groups[groupKey]) {
            groups[groupKey] = []
        }
        groups[groupKey].push(notification)
        return groups
    }, {})

    const handleSelectAll = () => {
        if (selectedNotifications.size === filteredNotifications.length) {
            setSelectedNotifications(new Set())
        } else {
            setSelectedNotifications(new Set(filteredNotifications.map((n) => n.id)))
        }
    }

    const handleSelectNotification = (id: number) => {
        const newSelected = new Set(selectedNotifications)
        if (newSelected.has(id)) {
            newSelected.delete(id)
        } else {
            newSelected.add(id)
        }
        setSelectedNotifications(newSelected)
    }

    const handleBulkMarkRead = async () => {
        for (const id of selectedNotifications) {
            const notification = notifications.find((n) => n.id === id)
            if (notification && !notification.is_read) {
                await markAsRead(id)
            }
        }
        setSelectedNotifications(new Set())
    }

    const handleBulkArchive = async () => {
        for (const id of selectedNotifications) {
            await archiveNotification(id)
        }
        setSelectedNotifications(new Set())
    }

    const handleBulkDelete = async () => {
        for (const id of selectedNotifications) {
            await dismissNotification(id)
        }
        setSelectedNotifications(new Set())
    }

    return (
        <div className="min-h-screen bg-background">
            <div className="max-w-4xl mx-auto px-4 py-8">
                {/* Header */}
                <div className="flex items-center justify-between mb-8">
                    <div>
                        <h1 className="text-h2 font-bold text-text-primary">Notifications</h1>
                        <p className="text-text-muted mt-1">
                            {unreadCount > 0 ? (
                                <span>You have <span className="text-accent font-medium">{unreadCount}</span> unread notification{unreadCount !== 1 && 's'}</span>
                            ) : (
                                <span>All caught up! No unread notifications.</span>
                            )}
                        </p>
                    </div>
                    <div className="flex items-center gap-3">
                        {/* Connection status */}
                        <div className={cn(
                            "flex items-center gap-1.5 text-caption px-2 py-1 rounded-full",
                            isConnected ? "bg-success/10 text-success" : "bg-warning/10 text-warning"
                        )}>
                            <span className={cn("h-2 w-2 rounded-full", isConnected ? "bg-success" : "bg-warning")} />
                            {isConnected ? 'Live' : 'Polling'}
                        </div>
                        
                        <Button variant="ghost" size="sm" onClick={() => fetchNotifications()}>
                            <RefreshCw className={cn("h-4 w-4", isLoading && "animate-spin")} />
                        </Button>
                        
                        <Link to="/settings/notifications">
                            <Button variant="ghost" size="sm">
                                <Settings className="h-4 w-4 mr-2" />
                                Settings
                            </Button>
                        </Link>
                    </div>
                </div>

                {/* Filters */}
                <div className="bg-background-surface border border-border rounded-xl p-4 mb-6">
                    <div className="flex flex-col sm:flex-row gap-4">
                        {/* Search */}
                        <div className="flex-1 relative">
                            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-text-muted" />
                            <Input
                                placeholder="Search notifications..."
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                                className="pl-10"
                            />
                        </div>

                        {/* Type filter */}
                        <select
                            value={typeFilter}
                            onChange={(e) => setTypeFilter(e.target.value)}
                            className="bg-background border border-border rounded-lg px-3 py-2 text-body-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-accent"
                        >
                            {NOTIFICATION_TYPE_OPTIONS.map((option) => (
                                <option key={option.value} value={option.value}>
                                    {option.label}
                                </option>
                            ))}
                        </select>

                        {/* Priority filter */}
                        <select
                            value={priorityFilter}
                            onChange={(e) => setPriorityFilter(e.target.value)}
                            className="bg-background border border-border rounded-lg px-3 py-2 text-body-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-accent"
                        >
                            {PRIORITY_OPTIONS.map((option) => (
                                <option key={option.value} value={option.value}>
                                    {option.label}
                                </option>
                            ))}
                        </select>

                        {/* Unread only toggle */}
                        <button
                            onClick={() => setShowUnreadOnly(!showUnreadOnly)}
                            className={cn(
                                "flex items-center gap-2 px-3 py-2 rounded-lg border text-body-sm font-medium transition-colors",
                                showUnreadOnly
                                    ? "bg-accent/10 border-accent text-accent"
                                    : "border-border text-text-secondary hover:text-text-primary"
                            )}
                        >
                            <Bell className="h-4 w-4" />
                            Unread only
                        </button>
                    </div>

                    {/* Bulk actions */}
                    {selectedNotifications.size > 0 && (
                        <div className="flex items-center gap-3 mt-4 pt-4 border-t border-border">
                            <span className="text-body-sm text-text-muted">
                                {selectedNotifications.size} selected
                            </span>
                            <Button variant="ghost" size="sm" onClick={handleBulkMarkRead}>
                                <Check className="h-4 w-4 mr-1" />
                                Mark read
                            </Button>
                            <Button variant="ghost" size="sm" onClick={handleBulkArchive}>
                                <Archive className="h-4 w-4 mr-1" />
                                Archive
                            </Button>
                            <Button variant="ghost" size="sm" onClick={handleBulkDelete} className="text-danger hover:text-danger">
                                <Trash2 className="h-4 w-4 mr-1" />
                                Delete
                            </Button>
                        </div>
                    )}
                </div>

                {/* Quick actions */}
                <div className="flex items-center justify-between mb-6">
                    <div className="flex items-center gap-2">
                        <input
                            type="checkbox"
                            checked={selectedNotifications.size === filteredNotifications.length && filteredNotifications.length > 0}
                            onChange={handleSelectAll}
                            className="rounded border-border"
                        />
                        <span className="text-body-sm text-text-muted">Select all</span>
                    </div>
                    <div className="flex items-center gap-2">
                        {unreadCount > 0 && (
                            <Button variant="ghost" size="sm" onClick={markAllAsRead}>
                                <CheckCheck className="h-4 w-4 mr-1" />
                                Mark all read
                            </Button>
                        )}
                        <Button variant="ghost" size="sm" onClick={clearReadNotifications}>
                            <Trash2 className="h-4 w-4 mr-1" />
                            Clear read
                        </Button>
                    </div>
                </div>

                {/* Notifications list */}
                {isLoading && notifications.length === 0 ? (
                    <div className="text-center py-16">
                        <Loader2 className="h-8 w-8 mx-auto mb-4 animate-spin text-text-muted" />
                        <p className="text-text-muted">Loading notifications...</p>
                    </div>
                ) : filteredNotifications.length === 0 ? (
                    <div className="text-center py-16 bg-background-surface border border-border rounded-xl">
                        <Bell className="h-12 w-12 mx-auto mb-4 text-text-muted opacity-50" />
                        <h3 className="text-h4 font-medium text-text-primary mb-2">No notifications</h3>
                        <p className="text-text-muted">
                            {searchQuery || typeFilter || priorityFilter || showUnreadOnly
                                ? "No notifications match your filters. Try adjusting them."
                                : "You're all caught up! Check back later for new notifications."}
                        </p>
                    </div>
                ) : (
                    <div className="space-y-8">
                        {Object.entries(groupedNotifications).map(([groupName, groupNotifications]: [string, Notification[]]) => (
                            <div key={groupName}>
                                <h3 className="text-body-sm font-medium text-text-muted mb-3 sticky top-16 bg-background py-2 z-10">
                                    {groupName}
                                </h3>
                                <div className="space-y-2">
                                    {groupNotifications.map((notification: Notification) => {
                                        const Icon = getNotificationIcon(notification.notification_type)
                                        const colorClass = getNotificationColor(notification.notification_type, notification.priority)
                                        const isHighlighted = highlightId === notification.id

                                        return (
                                            <div
                                                key={notification.id}
                                                id={`notification-${notification.id}`}
                                                className={cn(
                                                    "flex items-start gap-4 p-4 bg-background-surface border rounded-xl transition-all",
                                                    notification.is_read ? "opacity-60 hover:opacity-80" : "border-l-4",
                                                    notification.is_read ? "border-border" : colorClass,
                                                    selectedNotifications.has(notification.id) && "ring-2 ring-accent",
                                                    isHighlighted && "ring-2 ring-accent animate-pulse"
                                                )}
                                            >
                                                {/* Checkbox */}
                                                <input
                                                    type="checkbox"
                                                    checked={selectedNotifications.has(notification.id)}
                                                    onChange={() => handleSelectNotification(notification.id)}
                                                    className="mt-1 rounded border-border"
                                                />

                                                {/* Icon */}
                                                <div className={cn(
                                                    "h-10 w-10 rounded-full flex items-center justify-center shrink-0",
                                                    colorClass
                                                )}>
                                                    <Icon className="h-5 w-5" />
                                                </div>

                                                {/* Content */}
                                                <div className="flex-1 min-w-0">
                                                    <div className="flex items-start justify-between gap-4">
                                                        <div>
                                                            <h4 className="text-body font-medium text-text-primary">
                                                                {notification.title}
                                                            </h4>
                                                            <p className="text-body-sm text-text-secondary mt-1">
                                                                {notification.body}
                                                            </p>
                                                            <div className="flex items-center gap-3 mt-2">
                                                                <span className="text-caption text-text-muted">
                                                                    {formatRelativeTime(notification.created_at)}
                                                                </span>
                                                                {notification.priority !== 'normal' && (
                                                                    <span className={cn(
                                                                        "text-caption px-2 py-0.5 rounded-full",
                                                                        notification.priority === 'urgent' && "bg-danger/10 text-danger",
                                                                        notification.priority === 'high' && "bg-warning/10 text-warning",
                                                                        notification.priority === 'low' && "bg-text-muted/10 text-text-muted"
                                                                    )}>
                                                                        {notification.priority}
                                                                    </span>
                                                                )}
                                                                {notification.company_name && (
                                                                    <span className="text-caption text-text-muted">
                                                                        {notification.company_name}
                                                                    </span>
                                                                )}
                                                            </div>
                                                        </div>

                                                        {/* Actions */}
                                                        <div className="flex items-center gap-1 shrink-0">
                                                            {!notification.is_read && (
                                                                <Button
                                                                    variant="ghost"
                                                                    size="sm"
                                                                    onClick={() => markAsRead(notification.id)}
                                                                    title="Mark as read"
                                                                >
                                                                    <Check className="h-4 w-4" />
                                                                </Button>
                                                            )}
                                                            <Button
                                                                variant="ghost"
                                                                size="sm"
                                                                onClick={() => archiveNotification(notification.id)}
                                                                title="Archive"
                                                            >
                                                                <Archive className="h-4 w-4" />
                                                            </Button>
                                                            <Button
                                                                variant="ghost"
                                                                size="sm"
                                                                onClick={() => dismissNotification(notification.id)}
                                                                title="Delete"
                                                                className="text-danger hover:text-danger"
                                                            >
                                                                <Trash2 className="h-4 w-4" />
                                                            </Button>
                                                        </div>
                                                    </div>

                                                    {/* Action button - Navigate to notification target */}
                                                    {hasValidAction(notification) && (
                                                        <button
                                                            onClick={() => navigateToNotification(notification)}
                                                            disabled={isNavigating}
                                                            className="inline-flex items-center gap-1 mt-3 text-body-sm text-accent hover:underline disabled:opacity-50 disabled:cursor-not-allowed"
                                                        >
                                                            <ExternalLink className="h-3.5 w-3.5" />
                                                            View details
                                                            {isNavigating && <Loader2 className="h-3 w-3 animate-spin ml-1" />}
                                                        </button>
                                                    )}
                                                </div>

                                                {/* Unread indicator */}
                                                {!notification.is_read && (
                                                    <div className={cn(
                                                        "h-3 w-3 rounded-full shrink-0",
                                                        notification.priority === 'urgent' ? 'bg-danger' : 'bg-accent'
                                                    )} />
                                                )}
                                            </div>
                                        )
                                    })}
                                </div>
                            </div>
                        ))}

                        {/* Load more */}
                        <div className="text-center pt-4">
                            <Button variant="ghost" onClick={() => fetchMore()}>
                                Load more notifications
                            </Button>
                        </div>
                    </div>
                )}
            </div>
        </div>
    )
}
