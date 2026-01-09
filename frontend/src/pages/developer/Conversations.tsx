/**
 * Developer Conversations Page
 * 
 * Lists all hiring conversations for the developer with filtering
 * and navigation to individual conversation views.
 */

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
    MessageSquare, Briefcase, Building2, Bell, Filter,
    ChevronRight, Users
} from 'lucide-react'
import { Button, Card, Badge } from '@/components/ui'
import { ConversationList } from '@/components/conversations'
import { useDeveloperConversations, useDeveloperConversationUnread } from '@/hooks/useConversations'
import type { ConversationState } from '@/types/conversation'

type TabType = 'active' | 'pending' | 'all' | 'closed'

export default function DeveloperConversations() {
    const navigate = useNavigate()
    const [activeTab, setActiveTab] = useState<TabType>('active')
    
    const { data: unreadData } = useDeveloperConversationUnread()
    
    // Fetch conversations based on tab
    const activeQuery = useDeveloperConversations({ state: 'active' })
    const pendingQuery = useDeveloperConversations({ state: 'pending_acceptance' })
    const allQuery = useDeveloperConversations({ include_closed: false })
    const closedQuery = useDeveloperConversations({ include_closed: true })
    
    const getQueryForTab = () => {
        switch (activeTab) {
            case 'active':
                return activeQuery
            case 'pending':
                return pendingQuery
            case 'closed':
                return closedQuery
            default:
                return allQuery
        }
    }
    
    const { data, isLoading } = getQueryForTab()
    const conversations = data?.results || []
    
    const tabs = [
        { id: 'active', label: 'Active', count: activeQuery.data?.results?.length },
        { id: 'pending', label: 'Awaiting Response', count: pendingQuery.data?.results?.length },
        { id: 'all', label: 'All', count: allQuery.data?.results?.length },
        { id: 'closed', label: 'Closed' },
    ]
    
    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-h2">Conversations</h1>
                    <p className="text-text-secondary">
                        Your hiring conversations with companies
                    </p>
                </div>
                {unreadData && unreadData.total_unread_messages > 0 && (
                    <Badge variant="primary" size="md">
                        <Bell className="h-4 w-4 mr-1" />
                        {unreadData.total_unread_messages} unread
                    </Badge>
                )}
            </div>
            
            {/* Quick stats */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <Card className="p-4">
                    <div className="flex items-center gap-3">
                        <div className="p-2 bg-success/10 rounded-lg">
                            <MessageSquare className="h-5 w-5 text-success" />
                        </div>
                        <div>
                            <p className="text-sm text-text-secondary">Active Conversations</p>
                            <p className="text-xl font-semibold">
                                {activeQuery.data?.results?.length || 0}
                            </p>
                        </div>
                    </div>
                </Card>
                <Card className="p-4">
                    <div className="flex items-center gap-3">
                        <div className="p-2 bg-warning/10 rounded-lg">
                            <Bell className="h-5 w-5 text-warning" />
                        </div>
                        <div>
                            <p className="text-sm text-text-secondary">Awaiting Response</p>
                            <p className="text-xl font-semibold">
                                {pendingQuery.data?.results?.length || 0}
                            </p>
                        </div>
                    </div>
                </Card>
                <Card className="p-4">
                    <div className="flex items-center gap-3">
                        <div className="p-2 bg-accent/10 rounded-lg">
                            <Users className="h-5 w-5 text-accent" />
                        </div>
                        <div>
                            <p className="text-sm text-text-secondary">Unread Messages</p>
                            <p className="text-xl font-semibold">
                                {unreadData?.total_unread_messages || 0}
                            </p>
                        </div>
                    </div>
                </Card>
            </div>
            
            {/* Tabs */}
            <div className="border-b border-border">
                <nav className="flex gap-4">
                    {tabs.map((tab) => (
                        <button
                            key={tab.id}
                            onClick={() => setActiveTab(tab.id as TabType)}
                            className={`
                                pb-3 px-1 text-sm font-medium border-b-2 transition-colors
                                ${activeTab === tab.id 
                                    ? 'border-accent text-accent' 
                                    : 'border-transparent text-text-secondary hover:text-text-primary'
                                }
                            `}
                        >
                            {tab.label}
                            {tab.count !== undefined && tab.count > 0 && (
                                <Badge variant="default" size="sm" className="ml-2">
                                    {tab.count}
                                </Badge>
                            )}
                        </button>
                    ))}
                </nav>
            </div>
            
            {/* Conversation list */}
            <ConversationList
                conversations={conversations}
                userType="developer"
                isLoading={isLoading}
                linkPrefix="/developer/conversations"
                emptyMessage={
                    activeTab === 'active'
                        ? 'No active conversations. Express interest in jobs to start conversations!'
                        : activeTab === 'pending'
                        ? 'No conversations awaiting response.'
                        : 'No conversations yet.'
                }
            />
            
            {/* CTA to find matches */}
            {conversations.length === 0 && !isLoading && (
                <Card className="text-center py-8">
                    <Briefcase className="h-12 w-12 mx-auto mb-4 text-accent" />
                    <h3 className="text-h4 mb-2">Find Your Next Opportunity</h3>
                    <p className="text-text-secondary mb-4">
                        Browse job matches and express interest to start conversations with companies.
                    </p>
                    <Button onClick={() => navigate('/developer/matches')}>
                        View Job Matches
                        <ChevronRight className="h-4 w-4 ml-1" />
                    </Button>
                </Card>
            )}
        </div>
    )
}
