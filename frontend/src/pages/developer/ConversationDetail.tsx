/**
 * Developer Conversation Detail Page
 * 
 * Wraps the ConversationView component for the developer context.
 */

import { ConversationView } from '@/components/conversations'

export default function DeveloperConversationDetail() {
    return <ConversationView userType="developer" />
}
