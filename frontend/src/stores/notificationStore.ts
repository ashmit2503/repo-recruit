/**
 * Zustand store for notifications with WebSocket and polling support.
 */

import { create } from 'zustand'
import { subscribeWithSelector } from 'zustand/middleware'
import type {
    Notification,
    NotificationListItem,
    NotificationUnreadCount,
    NotificationPreferences,
    WSIncomingMessage,
} from '@/types'
import { notificationsApi, notificationPreferencesApi } from '@/api'

interface NotificationState {
    // Data
    notifications: Notification[]
    unreadCount: number
    highPriorityCount: number
    countByType: Record<string, number>
    preferences: NotificationPreferences | null
    
    // Connection state
    isConnected: boolean
    connectionError: string | null
    lastFetchTime: string | null
    
    // Loading states
    isLoading: boolean
    isLoadingMore: boolean
    
    // Pagination
    hasMore: boolean
    currentPage: number
    
    // Actions
    fetchNotifications: (page?: number) => Promise<void>
    fetchUnreadCount: () => Promise<void>
    fetchPreferences: () => Promise<void>
    updatePreferences: (data: Partial<NotificationPreferences>) => Promise<void>
    markAsRead: (id: number) => Promise<void>
    markAllAsRead: () => Promise<void>
    archiveNotification: (id: number) => Promise<void>
    dismissNotification: (id: number) => Promise<void>
    clearReadNotifications: () => Promise<void>
    addNotification: (notification: Notification) => void
    setConnectionStatus: (connected: boolean, error?: string | null) => void
    pollForUpdates: () => Promise<void>
    reset: () => void
}

const initialState = {
    notifications: [],
    unreadCount: 0,
    highPriorityCount: 0,
    countByType: {},
    preferences: null,
    isConnected: false,
    connectionError: null,
    lastFetchTime: null,
    isLoading: false,
    isLoadingMore: false,
    hasMore: true,
    currentPage: 1,
}

export const useNotificationStore = create<NotificationState>()(
    subscribeWithSelector((set, get) => ({
        ...initialState,

        fetchNotifications: async (page = 1) => {
            const isFirstPage = page === 1
            set({ [isFirstPage ? 'isLoading' : 'isLoadingMore']: true })
            
            try {
                const response = await notificationsApi.list({ page })
                
                set((state) => ({
                    notifications: isFirstPage 
                        ? response.results as unknown as Notification[]
                        : [...state.notifications, ...(response.results as unknown as Notification[])],
                    hasMore: response.next !== null,
                    currentPage: page,
                    isLoading: false,
                    isLoadingMore: false,
                    lastFetchTime: new Date().toISOString(),
                }))
            } catch (error) {
                console.error('Failed to fetch notifications:', error)
                set({ isLoading: false, isLoadingMore: false })
            }
        },

        fetchUnreadCount: async () => {
            try {
                const data = await notificationsApi.getUnreadCount()
                set({
                    unreadCount: data.count,
                    highPriorityCount: data.high_priority_count,
                    countByType: data.by_type,
                })
            } catch (error) {
                console.error('Failed to fetch unread count:', error)
            }
        },

        fetchPreferences: async () => {
            try {
                const preferences = await notificationPreferencesApi.get()
                set({ preferences })
            } catch (error) {
                console.error('Failed to fetch notification preferences:', error)
            }
        },

        updatePreferences: async (data) => {
            try {
                const updated = await notificationPreferencesApi.update(data)
                set({ preferences: updated })
            } catch (error) {
                console.error('Failed to update preferences:', error)
                throw error
            }
        },

        markAsRead: async (id) => {
            try {
                await notificationsApi.markRead(id)
                
                set((state) => ({
                    notifications: state.notifications.map((n) =>
                        n.id === id ? { ...n, is_read: true, read_at: new Date().toISOString() } : n
                    ),
                    unreadCount: Math.max(0, state.unreadCount - 1),
                }))
            } catch (error) {
                console.error('Failed to mark notification as read:', error)
                throw error
            }
        },

        markAllAsRead: async () => {
            try {
                await notificationsApi.markAllRead({ mark_all: true })
                
                set((state) => ({
                    notifications: state.notifications.map((n) => ({
                        ...n,
                        is_read: true,
                        read_at: n.read_at || new Date().toISOString(),
                    })),
                    unreadCount: 0,
                    highPriorityCount: 0,
                    countByType: {},
                }))
            } catch (error) {
                console.error('Failed to mark all notifications as read:', error)
                throw error
            }
        },

        archiveNotification: async (id) => {
            try {
                await notificationsApi.archive(id)
                
                set((state) => ({
                    notifications: state.notifications.filter((n) => n.id !== id),
                }))
            } catch (error) {
                console.error('Failed to archive notification:', error)
                throw error
            }
        },

        dismissNotification: async (id) => {
            try {
                await notificationsApi.dismiss(id)
                
                const notification = get().notifications.find((n) => n.id === id)
                
                set((state) => ({
                    notifications: state.notifications.filter((n) => n.id !== id),
                    unreadCount: notification && !notification.is_read 
                        ? Math.max(0, state.unreadCount - 1) 
                        : state.unreadCount,
                }))
            } catch (error) {
                console.error('Failed to dismiss notification:', error)
                throw error
            }
        },

        clearReadNotifications: async () => {
            try {
                await notificationsApi.clearAll()
                
                set((state) => ({
                    notifications: state.notifications.filter((n) => !n.is_read),
                }))
            } catch (error) {
                console.error('Failed to clear notifications:', error)
                throw error
            }
        },

        addNotification: (notification) => {
            set((state) => ({
                notifications: [notification, ...state.notifications],
                unreadCount: state.unreadCount + 1,
                highPriorityCount: ['high', 'urgent'].includes(notification.priority)
                    ? state.highPriorityCount + 1
                    : state.highPriorityCount,
            }))
        },

        setConnectionStatus: (connected, error = null) => {
            set({ isConnected: connected, connectionError: error })
        },

        pollForUpdates: async () => {
            const { lastFetchTime } = get()
            
            try {
                const data = await notificationsApi.getRecent(lastFetchTime || undefined)
                
                if (data.notifications.length > 0) {
                    set((state) => {
                        // Filter out duplicates
                        const existingIds = new Set(state.notifications.map((n) => n.id))
                        const newNotifications = data.notifications.filter(
                            (n) => !existingIds.has(n.id)
                        )
                        
                        return {
                            notifications: [...newNotifications, ...state.notifications],
                            unreadCount: state.unreadCount + newNotifications.filter((n) => !n.is_read).length,
                            lastFetchTime: data.timestamp,
                        }
                    })
                } else {
                    set({ lastFetchTime: data.timestamp })
                }
            } catch (error) {
                console.error('Failed to poll for updates:', error)
            }
        },

        reset: () => {
            set(initialState)
        },
    }))
)

// Selector for unread notifications
export const selectUnreadNotifications = (state: NotificationState) =>
    state.notifications.filter((n) => !n.is_read)

// Selector for high priority notifications
export const selectHighPriorityNotifications = (state: NotificationState) =>
    state.notifications.filter((n) => ['high', 'urgent'].includes(n.priority) && !n.is_read)

// Handle WebSocket messages
export function handleWSMessage(message: WSIncomingMessage) {
    const store = useNotificationStore.getState()
    
    switch (message.type) {
        case 'connection_established':
            store.setConnectionStatus(true)
            useNotificationStore.setState({ unreadCount: message.unread_count })
            break
            
        case 'new_notification':
            store.addNotification(message.notification)
            break
            
        case 'unread_count':
            useNotificationStore.setState({ unreadCount: message.count })
            break
            
        case 'marked_read':
            useNotificationStore.setState({ unreadCount: message.unread_count })
            break
            
        case 'error':
            console.error('WebSocket error:', message.message)
            break
            
        case 'pong':
            // Heartbeat response - connection is alive
            break
    }
}
