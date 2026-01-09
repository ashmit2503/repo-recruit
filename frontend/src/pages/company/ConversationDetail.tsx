/**
 * Company Conversation Detail Page
 * 
 * Wraps the ConversationView component for the company context.
 */

import { ConversationView } from '@/components/conversations'

export default function CompanyConversationDetail() {
    return <ConversationView userType="company" />
}
