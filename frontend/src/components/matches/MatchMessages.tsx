/**
 * MatchMessages - Match-centric messaging component
 * 
 * This component displays the communication thread for a specific Match.
 * It replaces the generic Messages page with context-aware, workflow-integrated messaging.
 * 
 * Features:
 * - Displays messages in chronological order
 * - Supports sending messages (when permitted)
 * - Shows message types (initial contact, reply, interview request, etc.)
 * - Auto-marks messages as read
 * - Shows communication status and permissions
 */

import { useState, useEffect, useRef } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
    Send, MessageSquare, Clock, Check, CheckCheck,
    Loader2, AlertCircle, Calendar, Briefcase,
    Mail, MessageCircle, ChevronDown
} from 'lucide-react'
import { Button, Input } from '@/components/ui'
import { cn, formatRelativeTime } from '@/utils'
import { matchesApi } from '@/api/matches'
import type { 
    MatchMessage, 
    MatchMessageCreate, 
    MessageType,
    MatchMessagesResponse 
} from '@/types/match'

interface MatchMessagesProps {
    matchId: number
    userType: 'developer' | 'company'
    canSendMessage?: boolean
    className?: string
}

// Message type icons and labels
const messageTypeConfig: Record<MessageType, { icon: React.ElementType; label: string; color: string }> = {
    initial_contact: { icon: Mail, label: 'Initial Contact', color: 'text-primary' },
    reply: { icon: MessageCircle, label: 'Reply', color: 'text-text-secondary' },
    interview_request: { icon: Calendar, label: 'Interview Request', color: 'text-accent' },
    interview_details: { icon: Calendar, label: 'Interview Details', color: 'text-accent' },
    offer: { icon: Briefcase, label: 'Job Offer', color: 'text-success' },
    offer_response: { icon: Briefcase, label: 'Offer Response', color: 'text-success' },
    general: { icon: MessageSquare, label: 'Message', color: 'text-text-secondary' },
    system: { icon: AlertCircle, label: 'System', color: 'text-warning' },
}

// Format message timestamp
const formatMessageTime = (dateString: string): string => {
    const date = new Date(dateString)
    const now = new Date()
    const isToday = date.toDateString() === now.toDateString()
    
    if (isToday) {
        return date.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })
    }
    
    return date.toLocaleDateString('en-US', { 
        month: 'short', 
        day: 'numeric',
        hour: 'numeric',
        minute: '2-digit'
    })
}

// Individual message component
function MessageBubble({ 
    message, 
    isOwn,
    showType = true 
}: { 
    message: MatchMessage
    isOwn: boolean
    showType?: boolean
}) {
    const typeConfig = messageTypeConfig[message.message_type]
    const TypeIcon = typeConfig.icon

    return (
        <div className={cn(
            "flex flex-col max-w-[80%]",
            isOwn ? "ml-auto items-end" : "mr-auto items-start"
        )}>
            {/* Message type badge (for special types) */}
            {showType && message.message_type !== 'general' && message.message_type !== 'reply' && (
                <div className={cn(
                    "flex items-center gap-1 text-xs mb-1",
                    typeConfig.color
                )}>
                    <TypeIcon className="w-3 h-3" />
                    <span>{typeConfig.label}</span>
                </div>
            )}
            
            {/* Message bubble */}
            <div className={cn(
                "rounded-2xl px-4 py-2 shadow-sm",
                isOwn 
                    ? "bg-primary text-white rounded-br-sm" 
                    : "bg-background-secondary text-text-primary rounded-bl-sm"
            )}>
                {/* Subject if present */}
                {message.subject && (
                    <p className={cn(
                        "font-medium text-sm mb-1",
                        isOwn ? "text-white/90" : "text-text-primary"
                    )}>
                        {message.subject}
                    </p>
                )}
                
                {/* Message body */}
                <p className="whitespace-pre-wrap text-sm">{message.body}</p>
            </div>
            
            {/* Timestamp and read status */}
            <div className={cn(
                "flex items-center gap-1 mt-1 text-xs text-text-muted"
            )}>
                <span>{formatMessageTime(message.created_at)}</span>
                {isOwn && (
                    message.is_read 
                        ? <CheckCheck className="w-3 h-3 text-primary" />
                        : <Check className="w-3 h-3" />
                )}
            </div>
        </div>
    )
}

// Main component
export function MatchMessages({ 
    matchId, 
    userType, 
    canSendMessage: canSendProp,
    className 
}: MatchMessagesProps) {
    const queryClient = useQueryClient()
    const messagesEndRef = useRef<HTMLDivElement>(null)
    const [newMessage, setNewMessage] = useState('')
    const [messageType, setMessageType] = useState<MessageType>('general')
    const [subject, setSubject] = useState('')
    const [showTypeSelector, setShowTypeSelector] = useState(false)

    // Fetch messages
    const { data, isLoading, error } = useQuery({
        queryKey: ['match-messages', matchId, userType],
        queryFn: () => userType === 'developer' 
            ? matchesApi.getDeveloperMatchMessages(matchId)
            : matchesApi.getCompanyMatchMessages(matchId),
        refetchInterval: 30000, // Refresh every 30 seconds
    })

    const messages = data?.messages ?? []
    const canSendMessage = canSendProp ?? data?.can_send_message ?? false

    // Send message mutation
    const sendMessageMutation = useMutation({
        mutationFn: (messageData: MatchMessageCreate) => 
            userType === 'developer'
                ? matchesApi.sendDeveloperMessage(matchId, messageData)
                : matchesApi.sendCompanyMessage(matchId, messageData),
        onSuccess: () => {
            setNewMessage('')
            setSubject('')
            setMessageType('general')
            queryClient.invalidateQueries({ queryKey: ['match-messages', matchId] })
            // Also invalidate the match detail to update unread counts
            queryClient.invalidateQueries({ queryKey: ['match', matchId] })
        },
    })

    // Scroll to bottom when messages change
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }, [messages])

    // Handle send message
    const handleSend = () => {
        if (!newMessage.trim()) return

        const messageData: MatchMessageCreate = {
            body: newMessage.trim(),
            message_type: messageType,
        }

        // Add subject for certain message types
        if (subject && ['initial_contact', 'interview_request', 'offer'].includes(messageType)) {
            messageData.subject = subject.trim()
        }

        sendMessageMutation.mutate(messageData)
    }

    // Handle key press
    const handleKeyPress = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            handleSend()
        }
    }

    // Requires subject for these types
    const requiresSubject = ['initial_contact', 'interview_request', 'offer'].includes(messageType)

    if (isLoading) {
        return (
            <div className={cn("flex items-center justify-center p-8", className)}>
                <Loader2 className="w-6 h-6 animate-spin text-primary" />
            </div>
        )
    }

    if (error) {
        return (
            <div className={cn("flex flex-col items-center justify-center p-8 text-center", className)}>
                <AlertCircle className="w-8 h-8 text-error mb-2" />
                <p className="text-text-secondary">Failed to load messages</p>
            </div>
        )
    }

    return (
        <div className={cn("flex flex-col h-full", className)}>
            {/* Messages list */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
                {messages.length === 0 ? (
                    <div className="flex flex-col items-center justify-center h-full text-center text-text-muted">
                        <MessageSquare className="w-12 h-12 mb-3 opacity-50" />
                        <p className="text-lg font-medium">No messages yet</p>
                        <p className="text-sm mt-1">
                            {canSendMessage 
                                ? "Start the conversation by sending a message"
                                : "Messages will appear here when the conversation starts"
                            }
                        </p>
                    </div>
                ) : (
                    messages.map((message) => (
                        <MessageBubble
                            key={message.id}
                            message={message}
                            isOwn={message.sender_type === userType}
                        />
                    ))
                )}
                <div ref={messagesEndRef} />
            </div>

            {/* Message input */}
            {canSendMessage ? (
                <div className="border-t border-border p-4">
                    {/* Message type selector */}
                    {userType === 'company' && (
                        <div className="mb-3">
                            <button
                                onClick={() => setShowTypeSelector(!showTypeSelector)}
                                className="flex items-center gap-2 text-sm text-text-secondary hover:text-text-primary"
                            >
                                {(() => {
                                    const config = messageTypeConfig[messageType]
                                    const Icon = config.icon
                                    return (
                                        <>
                                            <Icon className={cn("w-4 h-4", config.color)} />
                                            <span>{config.label}</span>
                                            <ChevronDown className={cn(
                                                "w-4 h-4 transition-transform",
                                                showTypeSelector && "rotate-180"
                                            )} />
                                        </>
                                    )
                                })()}
                            </button>
                            
                            {showTypeSelector && (
                                <div className="mt-2 flex flex-wrap gap-2">
                                    {(['general', 'interview_request', 'offer'] as MessageType[]).map((type) => {
                                        const config = messageTypeConfig[type]
                                        const Icon = config.icon
                                        return (
                                            <button
                                                key={type}
                                                onClick={() => {
                                                    setMessageType(type)
                                                    setShowTypeSelector(false)
                                                }}
                                                className={cn(
                                                    "flex items-center gap-1 px-3 py-1.5 rounded-full text-sm",
                                                    "border transition-colors",
                                                    messageType === type
                                                        ? "border-primary bg-primary/10 text-primary"
                                                        : "border-border hover:border-primary/50"
                                                )}
                                            >
                                                <Icon className="w-3.5 h-3.5" />
                                                <span>{config.label}</span>
                                            </button>
                                        )
                                    })}
                                </div>
                            )}
                        </div>
                    )}

                    {/* Subject field (for certain message types) */}
                    {requiresSubject && (
                        <Input
                            placeholder="Subject (required)"
                            value={subject}
                            onChange={(e) => setSubject(e.target.value)}
                            className="mb-2"
                        />
                    )}

                    {/* Message input */}
                    <div className="flex items-end gap-2">
                        <textarea
                            value={newMessage}
                            onChange={(e) => setNewMessage(e.target.value)}
                            onKeyPress={handleKeyPress}
                            placeholder="Type your message..."
                            rows={2}
                            className={cn(
                                "flex-1 resize-none rounded-lg border border-border",
                                "bg-background px-4 py-2 text-sm",
                                "focus:outline-none focus:ring-2 focus:ring-primary/50"
                            )}
                        />
                        <Button
                            onClick={handleSend}
                            disabled={
                                !newMessage.trim() || 
                                (requiresSubject && !subject.trim()) ||
                                sendMessageMutation.isPending
                            }
                            className="h-10 w-10 p-0"
                        >
                            {sendMessageMutation.isPending ? (
                                <Loader2 className="w-4 h-4 animate-spin" />
                            ) : (
                                <Send className="w-4 h-4" />
                            )}
                        </Button>
                    </div>

                    {/* Error message */}
                    {sendMessageMutation.isError && (
                        <p className="mt-2 text-sm text-error">
                            Failed to send message. Please try again.
                        </p>
                    )}
                </div>
            ) : (
                <div className="border-t border-border p-4 bg-background-secondary">
                    <p className="text-sm text-text-muted text-center">
                        {userType === 'developer' 
                            ? "Express interest in this match to start a conversation, or wait for the company to contact you."
                            : "This conversation has been closed."
                        }
                    </p>
                </div>
            )}
        </div>
    )
}

export default MatchMessages
