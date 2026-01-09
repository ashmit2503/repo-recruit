/**
 * ConversationList Component
 * 
 * Displays a list of hiring conversations with filtering and search.
 */

import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
    MessageSquare, Building2, User, Clock, CheckCircle,
    AlertCircle, Filter, Search, Bell
} from 'lucide-react'
import { Card, Badge, Avatar, Input, Select, Button } from '@/components/ui'
import type { ConversationListItem, ConversationState } from '@/types/conversation'
import { formatRelativeTime } from '@/utils'
import { cn } from '@/utils'

const STATE_COLORS: Record<ConversationState, 'default' | 'primary' | 'success' | 'warning' | 'danger'> = {
    pending_shortlist: 'default',
    pending_interest: 'default',
    pending_acceptance: 'warning',
    active: 'success',
    rejected: 'danger',
    hired: 'success',
    closed: 'default',
    archived: 'default',
}

interface ConversationListProps {
    conversations: ConversationListItem[]
    userType: 'developer' | 'company'
    isLoading?: boolean
    emptyMessage?: string
    linkPrefix: string  // e.g., "/developer/conversations" or "/company/conversations"
}

export default function ConversationList({
    conversations,
    userType,
    isLoading,
    emptyMessage = 'No conversations yet',
    linkPrefix,
}: ConversationListProps) {
    const [searchTerm, setSearchTerm] = useState('')
    const [stateFilter, setStateFilter] = useState<string>('all')
    
    const filteredConversations = conversations.filter((conv) => {
        // Search filter
        if (searchTerm) {
            const term = searchTerm.toLowerCase()
            const matchesJob = conv.job_title.toLowerCase().includes(term)
            const matchesCompany = conv.company_name.toLowerCase().includes(term)
            const matchesDeveloper = conv.developer_name.toLowerCase().includes(term)
            if (!matchesJob && !matchesCompany && !matchesDeveloper) {
                return false
            }
        }
        
        // State filter
        if (stateFilter !== 'all' && conv.state !== stateFilter) {
            return false
        }
        
        return true
    })
    
    if (isLoading) {
        return (
            <div className="space-y-3">
                {[1, 2, 3].map((i) => (
                    <Card key={i} className="animate-pulse">
                        <div className="flex gap-4 p-4">
                            <div className="h-12 w-12 rounded-full bg-background-secondary" />
                            <div className="flex-1 space-y-2">
                                <div className="h-4 w-1/3 bg-background-secondary rounded" />
                                <div className="h-3 w-1/2 bg-background-secondary rounded" />
                            </div>
                        </div>
                    </Card>
                ))}
            </div>
        )
    }
    
    return (
        <div className="space-y-4">
            {/* Filters */}
            <div className="flex gap-3">
                <div className="flex-1 relative">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-text-muted" />
                    <Input
                        placeholder="Search conversations..."
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                        className="pl-9"
                    />
                </div>
                <Select
                    value={stateFilter}
                    onValueChange={(value) => setStateFilter(value)}
                    placeholder="All States"
                    options={[
                        { value: 'all', label: 'All States' },
                        { value: 'active', label: 'Active' },
                        { value: 'pending_acceptance', label: 'Pending Acceptance' },
                        { value: 'hired', label: 'Hired' },
                        { value: 'rejected', label: 'Rejected' },
                        { value: 'closed', label: 'Closed' },
                    ]}
                    className="w-48"
                />
            </div>
            
            {/* List */}
            {filteredConversations.length === 0 ? (
                <Card className="text-center py-12">
                    <MessageSquare className="h-12 w-12 mx-auto mb-3 text-text-muted opacity-50" />
                    <p className="text-text-secondary">{emptyMessage}</p>
                </Card>
            ) : (
                <div className="space-y-2">
                    {filteredConversations.map((conversation) => (
                        <ConversationListCard
                            key={conversation.id}
                            conversation={conversation}
                            userType={userType}
                            linkPrefix={linkPrefix}
                        />
                    ))}
                </div>
            )}
        </div>
    )
}

interface ConversationListCardProps {
    conversation: ConversationListItem
    userType: 'developer' | 'company'
    linkPrefix: string
}

function ConversationListCard({ conversation, userType, linkPrefix }: ConversationListCardProps) {
    const unreadCount = userType === 'developer' 
        ? conversation.developer_unread_count 
        : conversation.company_unread_count
    
    const hasUnread = unreadCount > 0
    const isPendingAction = conversation.state === 'pending_acceptance' && userType === 'company'
    const isTerminal = ['rejected', 'hired', 'closed', 'archived'].includes(conversation.state)
    
    const cardContent = (
        <Card className={cn(
            "transition-colors",
            !isTerminal && "hover:border-accent/50 cursor-pointer",
            isTerminal && "opacity-70 cursor-default",
            hasUnread && !isTerminal && "border-accent/30 bg-accent/5",
            isPendingAction && "border-warning/50 bg-warning/5"
        )}>
                <div className="flex gap-4 p-4">
                    {/* Avatar */}
                    <Avatar
                        src={userType === 'developer' 
                            ? conversation.company_logo 
                            : conversation.developer_avatar
                        }
                        fallback={userType === 'developer' 
                            ? conversation.company_name 
                            : conversation.developer_name
                        }
                        size="md"
                    />
                    
                    {/* Content */}
                    <div className="flex-1 min-w-0">
                        <div className="flex items-start justify-between gap-2">
                            <div className="min-w-0">
                                <h3 className={cn(
                                    "font-medium truncate",
                                    hasUnread && "text-accent"
                                )}>
                                    {conversation.job_title}
                                </h3>
                                <p className="text-sm text-text-secondary flex items-center gap-1.5">
                                    {userType === 'developer' ? (
                                        <>
                                            <Building2 className="h-3.5 w-3.5" />
                                            {conversation.company_name}
                                        </>
                                    ) : (
                                        <>
                                            <User className="h-3.5 w-3.5" />
                                            {conversation.developer_name}
                                        </>
                                    )}
                                </p>
                            </div>
                            <div className="flex items-center gap-2 flex-shrink-0">
                                {hasUnread && (
                                    <Badge variant="primary" size="sm">
                                        {unreadCount} new
                                    </Badge>
                                )}
                                {isPendingAction && (
                                    <Badge variant="warning" size="sm">
                                        <Bell className="h-3 w-3 mr-1" />
                                        Action needed
                                    </Badge>
                                )}
                                <Badge variant={STATE_COLORS[conversation.state]} size="sm">
                                    {conversation.state_label}
                                </Badge>
                            </div>
                        </div>
                        
                        {/* Last message preview */}
                        {conversation.last_message_preview && (
                            <p className="text-sm text-text-muted mt-1 truncate">
                                {conversation.last_message_preview.sender_type === 'system' 
                                    ? '📋 ' 
                                    : conversation.last_message_preview.sender_type === 
                                      (userType === 'developer' ? 'developer' : 'company')
                                        ? 'You: '
                                        : ''
                                }
                                {conversation.last_message_preview.body}
                            </p>
                        )}
                        
                        {/* Footer */}
                        <div className="flex items-center gap-3 mt-2 text-xs text-text-muted">
                            <span className="flex items-center gap-1">
                                <MessageSquare className="h-3 w-3" />
                                {conversation.message_count} messages
                            </span>
                            {conversation.last_message_at && (
                                <span className="flex items-center gap-1">
                                    <Clock className="h-3 w-3" />
                                    {formatRelativeTime(conversation.last_message_at)}
                                </span>
                            )}
                        </div>
                    </div>
                </div>
            </Card>
        )
    
    // Only wrap in Link if not terminal (can still be opened)
    if (isTerminal) {
        return cardContent
    }
    
    return (
        <Link to={`${linkPrefix}/${conversation.id}`}>
            {cardContent}
        </Link>
    )
}

export { ConversationListCard }
