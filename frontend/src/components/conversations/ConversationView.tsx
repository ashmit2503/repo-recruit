/**
 * ConversationView Component
 * 
 * Main view for a hiring conversation showing:
 * - Job context header
 * - Candidate/Company info sidebar
 * - Hiring phase indicator
 * - Message timeline with system events
 * - Message composer (when allowed)
 */

import { useState, useEffect, useRef } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import {
    ArrowLeft, Send, Briefcase, Building2, MapPin, Clock,
    MessageSquare, Calendar, CheckCircle, XCircle, User,
    AlertCircle, Award, ChevronDown, Loader2
} from 'lucide-react'
import { Button, Card, Badge, Avatar, Input, Modal } from '@/components/ui'
import { useAuthStore } from '@/stores/authStore'
import {
    useDeveloperConversation,
    useCompanyConversation,
    useSendDeveloperMessage,
    useSendCompanyMessage,
    useAcceptInterest,
    useRejectInterest,
    useUpdateHiringPhase,
    useCloseConversation,
    useMarkHired,
} from '@/hooks/useConversations'
import type {
    ConversationWithMessages,
    ConversationMessage,
    ConversationState,
    HiringPhase,
    CONVERSATION_STATE_LABELS,
    HIRING_PHASE_LABELS,
    CONVERSATION_STATE_COLORS,
} from '@/types/conversation'
import { formatRelativeTime } from '@/utils'
import { cn } from '@/utils'

// State configuration
const STATE_LABELS: Record<ConversationState, string> = {
    pending_shortlist: 'Pending - No Communication',
    pending_interest: 'Pending - Developer Viewing',
    pending_acceptance: 'Awaiting Your Decision',
    active: 'Active',
    rejected: 'Declined',
    hired: 'Hired',
    closed: 'Closed',
    archived: 'Archived',
}

const PHASE_LABELS: Record<HiringPhase, string> = {
    initial: 'Initial Contact',
    screening: 'Screening',
    technical: 'Technical Interview',
    final: 'Final Interview',
    offer: 'Offer Stage',
    negotiation: 'Negotiation',
    completed: 'Completed',
}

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

interface ConversationViewProps {
    userType: 'developer' | 'company'
}

export default function ConversationView({ userType }: ConversationViewProps) {
    const { conversationId } = useParams<{ conversationId: string }>()
    const navigate = useNavigate()
    const { user } = useAuthStore()
    
    const id = parseInt(conversationId || '0')
    
    // Fetch conversation based on user type
    const developerQuery = useDeveloperConversation(userType === 'developer' ? id : 0)
    const companyQuery = useCompanyConversation(userType === 'company' ? id : 0)
    
    const { data: conversation, isLoading, error } = userType === 'developer' 
        ? developerQuery 
        : companyQuery
    
    // Message state
    const [messageBody, setMessageBody] = useState('')
    const messagesEndRef = useRef<HTMLDivElement>(null)
    
    // Mutations
    const sendDeveloperMessage = useSendDeveloperMessage(id)
    const sendCompanyMessage = useSendCompanyMessage(id)
    const acceptInterest = useAcceptInterest()
    const rejectInterest = useRejectInterest()
    const updatePhase = useUpdateHiringPhase()
    const closeConversation = useCloseConversation()
    const markHired = useMarkHired()
    const [showCloseConfirm, setShowCloseConfirm] = useState(false)
    const [isClosing, setIsClosing] = useState(false)
    
    const isSending = userType === 'developer' 
        ? sendDeveloperMessage.isPending 
        : sendCompanyMessage.isPending
    
    // Scroll to bottom when messages change
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }, [conversation?.messages])
    
    const handleSendMessage = async () => {
        if (!messageBody.trim() || isSending) return
        
        try {
            if (userType === 'developer') {
                await sendDeveloperMessage.mutateAsync({ body: messageBody })
            } else {
                await sendCompanyMessage.mutateAsync({ body: messageBody })
            }
            setMessageBody('')
        } catch (error) {
            console.error('Failed to send message:', error)
        }
    }
    
    const handleKeyPress = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            handleSendMessage()
        }
    }
    
    const handleAcceptInterest = async (introMessage?: string) => {
        try {
            await acceptInterest.mutateAsync({
                conversationId: id,
                request: introMessage ? { intro_message: introMessage } : undefined,
            })
        } catch (error) {
            console.error('Failed to accept interest:', error)
        }
    }
    
    const handleRejectInterest = async (reason?: string) => {
        try {
            await rejectInterest.mutateAsync({
                conversationId: id,
                request: reason ? { reason } : undefined,
            })
        } catch (error) {
            console.error('Failed to reject interest:', error)
        }
    }
    
    const handleMarkHired = async () => {
        try {
            await markHired.mutateAsync(id)
        } catch (error) {
            console.error('Failed to mark as hired:', error)
        }
    }
    
    if (isLoading) {
        return (
            <div className="flex items-center justify-center min-h-[400px]">
                <Loader2 className="h-8 w-8 animate-spin text-accent" />
            </div>
        )
    }
    
    if (error || !conversation) {
        return (
            <Card className="text-center py-12">
                <AlertCircle className="h-12 w-12 text-danger mx-auto mb-4" />
                <h3 className="text-h4 mb-2">Conversation Not Found</h3>
                <p className="text-text-secondary mb-4">
                    This conversation may have been deleted or you don't have access.
                </p>
                <Button onClick={() => navigate(-1)}>
                    <ArrowLeft className="h-4 w-4 mr-2" />
                    Go Back
                </Button>
            </Card>
        )
    }
    
    const canMessage = conversation.can_message
    const isPendingAcceptance = conversation.state === 'pending_acceptance'
    const isTerminal = ['rejected', 'hired', 'closed', 'archived'].includes(conversation.state)
    
    return (
        <div className="h-full flex flex-col">
            {/* Header */}
            <div className="border-b border-border bg-card">
                <div className="px-4 py-3">
                    {/* Back button and job title */}
                    <div className="flex items-center gap-3 mb-3">
                        <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => navigate(-1)}
                        >
                            <ArrowLeft className="h-4 w-4" />
                        </Button>
                        <div className="flex-1 min-w-0">
                            <h1 className="text-h4 truncate">
                                {conversation.job.title}
                            </h1>
                            <p className="text-sm text-text-secondary flex items-center gap-2">
                                <Building2 className="h-3.5 w-3.5" />
                                {conversation.company.name}
                                {conversation.job.location && (
                                    <>
                                        <span className="text-text-muted">•</span>
                                        <MapPin className="h-3.5 w-3.5" />
                                        {conversation.job.location}
                                    </>
                                )}
                            </p>
                        </div>
                        <div className="flex items-center gap-2">
                            <Badge variant={STATE_COLORS[conversation.state]}>
                                {STATE_LABELS[conversation.state]}
                            </Badge>
                            {conversation.match_score && (
                                <Badge variant="primary">
                                    {conversation.match_score}% Match
                                </Badge>
                            )}
                        </div>
                    </div>
                    
                    {/* Hiring phase progress */}
                    {conversation.state === 'active' && (
                        <div className="flex items-center gap-2 text-sm">
                            <span className="text-text-muted">Phase:</span>
                            <Badge variant="default" size="sm">
                                {PHASE_LABELS[conversation.hiring_phase]}
                            </Badge>
                            {userType === 'company' && (
                                <PhaseSelector
                                    currentPhase={conversation.hiring_phase}
                                    onSelect={(phase) => updatePhase.mutate({ 
                                        conversationId: id, 
                                        request: { phase, notify: true } 
                                    })}
                                />
                            )}
                        </div>
                    )}
                </div>
                
                {/* Pending acceptance actions (company only) */}
                {userType === 'company' && isPendingAcceptance && (
                    <div className="px-4 py-3 bg-warning/10 border-t border-warning/20">
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2">
                                <User className="h-5 w-5 text-warning" />
                                <span className="font-medium">
                                    {conversation.developer.full_name || conversation.developer.github_username} 
                                    {' '}expressed interest in this position
                                </span>
                            </div>
                            <div className="flex items-center gap-2">
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => handleRejectInterest()}
                                    disabled={rejectInterest.isPending}
                                >
                                    <XCircle className="h-4 w-4 mr-1" />
                                    Decline
                                </Button>
                                <Button
                                    size="sm"
                                    onClick={() => handleAcceptInterest()}
                                    disabled={acceptInterest.isPending}
                                >
                                    <CheckCircle className="h-4 w-4 mr-1" />
                                    Accept & Open Communication
                                </Button>
                            </div>
                        </div>
                    </div>
                )}
            </div>
            
            {/* Messages area */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
                {conversation.messages.length === 0 ? (
                    <div className="text-center py-12 text-text-muted">
                        <MessageSquare className="h-12 w-12 mx-auto mb-3 opacity-50" />
                        <p>No messages yet.</p>
                        {canMessage && (
                            <p className="text-sm mt-1">
                                Start the conversation by sending a message below.
                            </p>
                        )}
                    </div>
                ) : (
                    conversation.messages.map((message) => (
                        <MessageBubble
                            key={message.id}
                            message={message}
                            isOwnMessage={
                                (userType === 'developer' && message.sender_type === 'developer') ||
                                (userType === 'company' && message.sender_type === 'company')
                            }
                        />
                    ))
                )}
                <div ref={messagesEndRef} />
            </div>
            
            {/* Message composer */}
            {canMessage ? (
                <div className="border-t border-border bg-card p-4">
                    <div className="flex gap-2">
                        <textarea
                            value={messageBody}
                            onChange={(e) => setMessageBody(e.target.value)}
                            onKeyPress={handleKeyPress}
                            placeholder="Type your message..."
                            className="flex-1 resize-none rounded-lg border border-border bg-background px-4 py-2 text-text-primary placeholder:text-text-muted focus:outline-none focus:ring-2 focus:ring-accent min-h-[44px] max-h-[200px]"
                            rows={1}
                        />
                        <Button
                            onClick={handleSendMessage}
                            disabled={!messageBody.trim() || isSending}
                        >
                            {isSending ? (
                                <Loader2 className="h-4 w-4 animate-spin" />
                            ) : (
                                <Send className="h-4 w-4" />
                            )}
                        </Button>
                    </div>
                </div>
            ) : (
                <div className="border-t border-border bg-background-secondary p-4 text-center text-text-muted">
                    {isTerminal ? (
                        <p>This conversation has been {conversation.state}.</p>
                    ) : isPendingAcceptance && userType === 'developer' ? (
                        <p>Waiting for {conversation.company.name} to accept your interest.</p>
                    ) : (
                        <p>Messaging is not available for this conversation.</p>
                    )}
                </div>
            )}
            
            {/* Company actions footer */}
            {userType === 'company' && conversation.state === 'active' && (
                <div className="border-t border-border bg-card px-4 py-2 flex justify-end gap-2">
                    <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setShowCloseConfirm(true)}
                        disabled={closeConversation.isPending || isClosing}
                    >
                        Close Conversation
                    </Button>
                    <Button
                        variant="primary"
                        size="sm"
                        onClick={handleMarkHired}
                        disabled={markHired.isPending}
                    >
                        <Award className="h-4 w-4 mr-1" />
                        Mark as Hired
                    </Button>
                </div>
            )}

            {/* Close confirmation modal */}
            <Modal
                open={showCloseConfirm}
                onOpenChange={(open) => setShowCloseConfirm(open)}
                title="Close Conversation"
                description="Closing this conversation without marking the candidate as hired will mark them as rejected and notify them."
                size="sm"
            >
                <div className="space-y-4">
                    <p className="text-text-secondary">
                        Are you sure you want to close this conversation? This will mark the candidate as <strong>rejected</strong> and send them a notification.
                    </p>
                    <div className="flex justify-end gap-2">
                        <Button
                            variant="ghost"
                            onClick={() => setShowCloseConfirm(false)}
                            disabled={isClosing}
                        >
                            Cancel
                        </Button>
                        <Button
                            variant="danger"
                            onClick={async () => {
                                setIsClosing(true)
                                try {
                                    // Attempt to mark as rejected first (backend will also notify candidate)
                                    try {
                                        await rejectInterest.mutateAsync({ conversationId: id })
                                    } catch (err) {
                                        // If rejection endpoint is not applicable, ignore and proceed to close
                                        console.warn('Reject interest failed during close flow:', err)
                                    }

                                    await closeConversation.mutateAsync({ conversationId: id })
                                    setShowCloseConfirm(false)
                                } catch (error) {
                                    console.error('Failed to close conversation:', error)
                                } finally {
                                    setIsClosing(false)
                                }
                            }}
                            disabled={isClosing}
                        >
                            Yes, Close & Reject
                        </Button>
                    </div>
                </div>
            </Modal>
        </div>
    )
}

// ============================================
// SUB-COMPONENTS
// ============================================

interface MessageBubbleProps {
    message: ConversationMessage
    isOwnMessage: boolean
}

function MessageBubble({ message, isOwnMessage }: MessageBubbleProps) {
    const isSystem = message.sender_type === 'system'
    
    if (isSystem) {
        return (
            <div className="flex justify-center">
                <div className="bg-background-secondary rounded-lg px-4 py-2 text-sm text-text-secondary max-w-md text-center">
                    <p>{message.body}</p>
                    <span className="text-xs text-text-muted mt-1 block">
                        {formatRelativeTime(message.created_at)}
                    </span>
                </div>
            </div>
        )
    }
    
    return (
        <div className={cn(
            "flex",
            isOwnMessage ? "justify-end" : "justify-start"
        )}>
            <div className={cn(
                "max-w-[70%] rounded-lg px-4 py-2",
                isOwnMessage 
                    ? "bg-accent text-white" 
                    : "bg-card border border-border"
            )}>
                <div className="flex items-center gap-2 mb-1">
                    <span className={cn(
                        "text-sm font-medium",
                        isOwnMessage ? "text-white/90" : "text-text-primary"
                    )}>
                        {message.sender_name}
                    </span>
                    {message.message_type !== 'general' && message.message_type !== 'reply' && (
                        <Badge 
                            variant={isOwnMessage ? "default" : "primary"} 
                            size="sm"
                            className={isOwnMessage ? "bg-white/20 text-white" : ""}
                        >
                            {message.message_type.replace('_', ' ')}
                        </Badge>
                    )}
                </div>
                {message.subject && (
                    <p className={cn(
                        "font-medium mb-1",
                        isOwnMessage ? "text-white" : "text-text-primary"
                    )}>
                        {message.subject}
                    </p>
                )}
                <p className={cn(
                    "whitespace-pre-wrap",
                    isOwnMessage ? "text-white" : "text-text-primary"
                )}>
                    {message.body}
                </p>
                <span className={cn(
                    "text-xs mt-1 block",
                    isOwnMessage ? "text-white/70" : "text-text-muted"
                )}>
                    {formatRelativeTime(message.created_at)}
                    {message.is_read && isOwnMessage && " • Read"}
                </span>
            </div>
        </div>
    )
}

interface PhaseSelectorProps {
    currentPhase: HiringPhase
    onSelect: (phase: HiringPhase) => void
}

function PhaseSelector({ currentPhase, onSelect }: PhaseSelectorProps) {
    const [isOpen, setIsOpen] = useState(false)
    
    const phases: HiringPhase[] = [
        'initial', 'screening', 'technical', 'final', 'offer', 'negotiation', 'completed'
    ]
    
    return (
        <div className="relative">
            <Button
                variant="ghost"
                size="sm"
                onClick={() => setIsOpen(!isOpen)}
                className="text-xs"
            >
                Update Phase
                <ChevronDown className="h-3 w-3 ml-1" />
            </Button>
            
            {isOpen && (
                <>
                    <div 
                        className="fixed inset-0 z-10" 
                        onClick={() => setIsOpen(false)} 
                    />
                    <div className="absolute top-full left-0 mt-1 z-20 bg-card border border-border rounded-lg shadow-lg py-1 min-w-[160px]">
                        {phases.map((phase) => (
                            <button
                                key={phase}
                                className={cn(
                                    "w-full px-3 py-1.5 text-left text-sm hover:bg-background-secondary",
                                    phase === currentPhase && "bg-accent/10 text-accent"
                                )}
                                onClick={() => {
                                    onSelect(phase)
                                    setIsOpen(false)
                                }}
                            >
                                {PHASE_LABELS[phase]}
                            </button>
                        ))}
                    </div>
                </>
            )}
        </div>
    )
}
