/**
 * Company Conversations Page
 * 
 * Lists all hiring conversations for the company with filtering.
 */

import { useState, useMemo } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import {
    MessageSquare, Users, Bell, Briefcase,
    ChevronRight, UserCheck, CheckCircle
} from 'lucide-react'
import { Button, Card, Badge, Select } from '@/components/ui'
import { ConversationList } from '@/components/conversations'
import {
    useCompanyConversations,
    useCompanyConversationUnread,
} from '@/hooks/useConversations'
import { useCompanyJobs } from '@/hooks/useJobs'
import type { ConversationState } from '@/types/conversation'

type TabType = 'active' | 'closed'

export default function CompanyConversations() {
    const navigate = useNavigate()
    const [searchParams] = useSearchParams()
    const initialTab = searchParams.get('tab') as TabType || 'active'
    
    const [activeTab, setActiveTab] = useState<TabType>(initialTab === 'closed' ? 'closed' : 'active')
    const [selectedJobId, setSelectedJobId] = useState<string>('')
    
    const { data: unreadData } = useCompanyConversationUnread()
    const { data: jobs } = useCompanyJobs()
    
    // Fetch conversations based on tab and job filter
    const jobFilter = selectedJobId ? parseInt(selectedJobId) : undefined
    
    const activeQuery = useCompanyConversations({ 
        state: 'active',
        job_id: jobFilter,
    })
    const closedQuery = useCompanyConversations({ 
        include_closed: true,
        job_id: jobFilter,
    })
    
    // Global queries (no job filter) for metrics
    const globalActiveQuery = useCompanyConversations({ state: 'active' })
    const globalClosedQuery = useCompanyConversations({ include_closed: true })
    
    const getQueryForTab = () => {
        switch (activeTab) {
            case 'active':
                return activeQuery
            case 'closed':
                return closedQuery
            default:
                return activeQuery
        }
    }
    
    const { data, isLoading } = getQueryForTab()
    const conversations = data?.results || []
    
    // Filter closed conversations properly (only show closed/rejected/hired for closed tab)
    const filteredConversations = useMemo(() => {
        if (activeTab === 'closed') {
            return conversations.filter(c => ['closed', 'rejected', 'hired'].includes(c.state))
        }
        return conversations
    }, [conversations, activeTab])
    
    // Calculate job-filtered counts for tabs
    const activeCount = activeQuery.data?.results?.length || 0
    const closedCount = closedQuery.data?.results?.filter(c => 
        ['closed', 'rejected', 'hired'].includes(c.state)
    ).length || 0
    
    // Calculate global metrics (not filtered by job)
    const globalActiveCount = globalActiveQuery.data?.results?.length || 0
    const globalClosedList = globalClosedQuery.data?.results?.filter(c => 
        ['closed', 'rejected', 'hired'].includes(c.state)
    ) || []
    const globalClosedCount = globalClosedList.length
    const globalHiredCount = globalClosedList.filter(c => c.state === 'hired').length
    const hirePercentage = globalClosedCount > 0 
        ? Math.round((globalHiredCount / globalClosedCount) * 100) 
        : 0
    const unreadCount = unreadData?.total_unread_messages || 0
    
    const tabs = [
        { id: 'active', label: 'Active', count: activeCount },
        { id: 'closed', label: 'Closed', count: closedCount },
    ]
    
    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-h2">Candidate Conversations</h1>
                    <p className="text-text-secondary">
                        Manage hiring conversations with candidates
                    </p>
                </div>
                {unreadData && unreadData.total_unread_messages > 0 && (
                    <Badge variant="primary" size="md">
                        <Bell className="h-4 w-4 mr-1" />
                        {unreadData.total_unread_messages} unread
                    </Badge>
                )}
            </div>
            
            {/* Quick stats - Global metrics */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <Card className="p-4">
                    <div className="flex items-center gap-3">
                        <div className="p-2 bg-success/10 rounded-lg">
                            <MessageSquare className="h-5 w-5 text-success" />
                        </div>
                        <div>
                            <p className="text-sm text-text-secondary">Active</p>
                            <p className="text-xl font-semibold">
                                {globalActiveCount}
                            </p>
                        </div>
                    </div>
                </Card>
                <Card className="p-4">
                    <div className="flex items-center gap-3">
                        <div className="p-2 bg-muted/10 rounded-lg">
                            <CheckCircle className="h-5 w-5 text-muted" />
                        </div>
                        <div>
                            <p className="text-sm text-text-secondary">Closed</p>
                            <p className="text-xl font-semibold">
                                {globalClosedCount}
                            </p>
                        </div>
                    </div>
                </Card>
                <Card className={`p-4 ${unreadCount > 0 ? 'border-accent bg-accent/5' : ''}`}>
                    <div className="flex items-center gap-3">
                        <div className="p-2 bg-accent/10 rounded-lg">
                            <Bell className="h-5 w-5 text-accent" />
                        </div>
                        <div>
                            <p className="text-sm text-text-secondary">Unread</p>
                            <p className="text-xl font-semibold">
                                {unreadCount}
                            </p>
                        </div>
                    </div>
                </Card>
                <Card className="p-4">
                    <div className="flex items-center gap-3">
                        <div className="p-2 bg-primary/10 rounded-lg">
                            <UserCheck className="h-5 w-5 text-primary" />
                        </div>
                        <div>
                            <p className="text-sm text-text-secondary">Hire Rate</p>
                            <p className="text-xl font-semibold">
                                {hirePercentage}%
                            </p>
                        </div>
                    </div>
                </Card>
            </div>
            
            {/* Filters */}
            <div className="flex items-center gap-4">
                {/* Job filter */}
                <div className="flex items-center gap-2">
                    <Briefcase className="h-4 w-4 text-text-muted" />
                    <Select
                        value={selectedJobId}
                        onValueChange={(value) => setSelectedJobId(value)}
                        placeholder="All Jobs"
                        options={[
                            { value: '', label: 'All Jobs' },
                            ...(jobs?.map((job) => ({
                                value: String(job.id),
                                label: job.title,
                            })) || []),
                        ]}
                        className="w-64"
                    />
                </div>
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
                                <Badge 
                                    variant="default" 
                                    size="sm" 
                                    className="ml-2"
                                >
                                    {tab.count}
                                </Badge>
                            )}
                        </button>
                    ))}
                </nav>
            </div>
            
            {/* Conversation list */}
            <ConversationList
                conversations={filteredConversations}
                userType="company"
                isLoading={isLoading}
                linkPrefix="/company/conversations"
                emptyMessage={
                    activeTab === 'active'
                        ? 'No active conversations. Shortlist developers or wait for interest.'
                        : 'No closed conversations yet.'
                }
            />
            
            {/* CTA to browse candidates */}
            {filteredConversations.length === 0 && !isLoading && activeTab === 'active' && (
                <Card className="text-center py-8">
                    <Users className="h-12 w-12 mx-auto mb-4 text-accent" />
                    <h3 className="text-h4 mb-2">Find Great Candidates</h3>
                    <p className="text-text-secondary mb-4">
                        Browse matched candidates and shortlist them to start conversations.
                    </p>
                    <Button onClick={() => navigate('/company/candidates')}>
                        View Candidates
                        <ChevronRight className="h-4 w-4 ml-1" />
                    </Button>
                </Card>
            )}
        </div>
    )
}
