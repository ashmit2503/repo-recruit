/**
 * Hook for managing notifications with WebSocket and polling fallback.
 */

import { useCallback, useEffect, useRef, useState } from 'react'
import { useAuthStore } from '@/stores/authStore'
import { useNotificationStore, handleWSMessage } from '@/stores/notificationStore'
import type { 
    WSOutgoingMessage, 
    WSIncomingMessage, 
    Notification, 
    NotificationPreferences 
} from '@/types'

interface UseNotificationsOptions {
    /** Enable WebSocket connection */
    enableWebSocket?: boolean
    /** Polling interval in ms (fallback when WebSocket unavailable) */
    pollingInterval?: number
    /** Auto-fetch notifications on mount */
    autoFetch?: boolean
}

interface UseNotificationsReturn {
    // Data
    notifications: Notification[]
    unreadCount: number
    highPriorityCount: number
    preferences: NotificationPreferences | null
    
    // Status
    isLoading: boolean
    isConnected: boolean
    connectionError: string | null
    
    // Actions
    fetchNotifications: (page?: number) => Promise<void>
    fetchMore: () => Promise<void>
    fetchPreferences: () => Promise<void>
    markAsRead: (id: number) => Promise<void>
    markAllAsRead: () => Promise<void>
    archiveNotification: (id: number) => Promise<void>
    dismissNotification: (id: number) => Promise<void>
    clearReadNotifications: () => Promise<void>
    updatePreferences: (data: Partial<NotificationPreferences>) => Promise<void>
    
    // WebSocket
    sendMessage: (message: WSOutgoingMessage) => void
    reconnect: () => void
}

const WS_RECONNECT_DELAY = 3000
const WS_MAX_RECONNECT_ATTEMPTS = 5
const PING_INTERVAL = 30000

export function useNotifications(options: UseNotificationsOptions = {}): UseNotificationsReturn {
    const {
        enableWebSocket = true,
        pollingInterval = 30000,
        autoFetch = true,
    } = options

    const { accessToken, isAuthenticated } = useAuthStore()
    const {
        notifications,
        unreadCount,
        highPriorityCount,
        preferences,
        isLoading,
        isConnected,
        connectionError,
        hasMore,
        currentPage,
        fetchNotifications,
        fetchUnreadCount,
        fetchPreferences,
        updatePreferences,
        markAsRead,
        markAllAsRead,
        archiveNotification,
        dismissNotification,
        clearReadNotifications,
        setConnectionStatus,
        pollForUpdates,
    } = useNotificationStore()

    const wsRef = useRef<WebSocket | null>(null)
    const reconnectAttemptsRef = useRef(0)
    const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null)
    const pingIntervalRef = useRef<NodeJS.Timeout | null>(null)
    const pollingIntervalRef = useRef<NodeJS.Timeout | null>(null)
    const [isPolling, setIsPolling] = useState(false)

    // WebSocket connection
    const connectWebSocket = useCallback(() => {
        if (!isAuthenticated || !accessToken || !enableWebSocket) {
            return
        }

        // Clean up existing connection
        if (wsRef.current) {
            wsRef.current.close()
        }

        try {
            // Determine WebSocket URL
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
            const host = window.location.host
            const wsUrl = `${protocol}//${host}/ws/notifications/?token=${accessToken}`

            const ws = new WebSocket(wsUrl)
            wsRef.current = ws

            ws.onopen = () => {
                reconnectAttemptsRef.current = 0
                setConnectionStatus(true)
                
                // Start ping interval
                pingIntervalRef.current = setInterval(() => {
                    if (ws.readyState === WebSocket.OPEN) {
                        ws.send(JSON.stringify({ type: 'ping' }))
                    }
                }, PING_INTERVAL)
            }

            ws.onmessage = (event) => {
                try {
                    const message: WSIncomingMessage = JSON.parse(event.data)
                    handleWSMessage(message)
                } catch (error) {
                    console.error('[WS] Failed to parse message:', error)
                }
            }

            ws.onerror = (error) => {
                console.error('[WS] Error:', error)
                setConnectionStatus(false, 'WebSocket error')
            }

            ws.onclose = (event) => {
                setConnectionStatus(false)
                
                // Clear ping interval
                if (pingIntervalRef.current) {
                    clearInterval(pingIntervalRef.current)
                }
                
                // Attempt reconnection
                if (reconnectAttemptsRef.current < WS_MAX_RECONNECT_ATTEMPTS && isAuthenticated) {
                    reconnectAttemptsRef.current++
                    const delay = WS_RECONNECT_DELAY * Math.pow(2, reconnectAttemptsRef.current - 1)
                    
                    reconnectTimeoutRef.current = setTimeout(connectWebSocket, delay)
                } else {
                    setIsPolling(true)
                }
            }
        } catch (error) {
            console.error('[WS] Failed to connect:', error)
            setConnectionStatus(false, 'Failed to connect')
            setIsPolling(true)
        }
    }, [isAuthenticated, accessToken, enableWebSocket, setConnectionStatus])

    // Send WebSocket message
    const sendMessage = useCallback((message: WSOutgoingMessage) => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
            wsRef.current.send(JSON.stringify(message))
        } else {
            console.warn('[WS] Cannot send message - not connected')
        }
    }, [])

    // Manual reconnect
    const reconnect = useCallback(() => {
        reconnectAttemptsRef.current = 0
        setIsPolling(false)
        connectWebSocket()
    }, [connectWebSocket])

    // Fetch more (pagination)
    const fetchMore = useCallback(async () => {
        if (hasMore && !isLoading) {
            await fetchNotifications(currentPage + 1)
        }
    }, [hasMore, isLoading, currentPage, fetchNotifications])

    // Initialize connection and fetch data
    useEffect(() => {
        if (isAuthenticated && autoFetch) {
            fetchNotifications()
            fetchUnreadCount()
            fetchPreferences()
        }
    }, [isAuthenticated, autoFetch, fetchNotifications, fetchUnreadCount, fetchPreferences])

    // WebSocket connection management
    useEffect(() => {
        if (enableWebSocket && isAuthenticated) {
            connectWebSocket()
        }

        return () => {
            if (wsRef.current) {
                wsRef.current.close()
            }
            if (reconnectTimeoutRef.current) {
                clearTimeout(reconnectTimeoutRef.current)
            }
            if (pingIntervalRef.current) {
                clearInterval(pingIntervalRef.current)
            }
        }
    }, [enableWebSocket, isAuthenticated, connectWebSocket])

    // Polling fallback
    useEffect(() => {
        if (isPolling && isAuthenticated && pollingInterval > 0) {
            pollingIntervalRef.current = setInterval(() => {
                pollForUpdates()
                fetchUnreadCount()
            }, pollingInterval)

            return () => {
                if (pollingIntervalRef.current) {
                    clearInterval(pollingIntervalRef.current)
                }
            }
        }
    }, [isPolling, isAuthenticated, pollingInterval, pollForUpdates, fetchUnreadCount])

    // Clean up on unmount or logout
    useEffect(() => {
        if (!isAuthenticated) {
            if (wsRef.current) {
                wsRef.current.close()
            }
            setIsPolling(false)
        }
    }, [isAuthenticated])

    return {
        notifications,
        unreadCount,
        highPriorityCount,
        preferences,
        isLoading,
        isConnected,
        connectionError,
        fetchNotifications,
        fetchMore,
        fetchPreferences,
        markAsRead,
        markAllAsRead,
        archiveNotification,
        dismissNotification,
        clearReadNotifications,
        updatePreferences,
        sendMessage,
        reconnect,
    }
}

export default useNotifications
