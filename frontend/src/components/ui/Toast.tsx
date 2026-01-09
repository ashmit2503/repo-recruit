/**
 * Simple toast notification component and store.
 */

import { create } from 'zustand'
import { useEffect } from 'react'
import { cn } from '@/utils'
import { X, CheckCircle, AlertCircle, Info, AlertTriangle } from 'lucide-react'

export type ToastType = 'success' | 'error' | 'warning' | 'info'

export interface Toast {
    id: string
    message: string
    type: ToastType
    duration?: number
}

interface ToastStore {
    toasts: Toast[]
    addToast: (message: string, type: ToastType, duration?: number) => void
    removeToast: (id: string) => void
}

export const useToastStore = create<ToastStore>((set, get) => ({
    toasts: [],
    addToast: (message, type, duration = 5000) => {
        const id = `toast-${Date.now()}-${Math.random().toString(36).substring(7)}`
        set((state) => ({
            toasts: [...state.toasts, { id, message, type, duration }],
        }))
        
        // Auto-remove after duration
        if (duration > 0) {
            setTimeout(() => {
                get().removeToast(id)
            }, duration)
        }
    },
    removeToast: (id) => {
        set((state) => ({
            toasts: state.toasts.filter((t) => t.id !== id),
        }))
    },
}))

/**
 * Hook to easily show toasts
 */
export function useToast() {
    const { addToast } = useToastStore()
    
    return {
        success: (message: string, duration?: number) => addToast(message, 'success', duration),
        error: (message: string, duration?: number) => addToast(message, 'error', duration),
        warning: (message: string, duration?: number) => addToast(message, 'warning', duration),
        info: (message: string, duration?: number) => addToast(message, 'info', duration),
        toast: (message: string, type: ToastType, duration?: number) => addToast(message, type, duration),
    }
}

const iconMap: Record<ToastType, typeof CheckCircle> = {
    success: CheckCircle,
    error: AlertCircle,
    warning: AlertTriangle,
    info: Info,
}

const colorMap: Record<ToastType, string> = {
    success: 'bg-success/10 border-success/30 text-success',
    error: 'bg-danger/10 border-danger/30 text-danger',
    warning: 'bg-warning/10 border-warning/30 text-warning',
    info: 'bg-accent/10 border-accent/30 text-accent',
}

function ToastItem({ toast, onRemove }: { toast: Toast; onRemove: () => void }) {
    const Icon = iconMap[toast.type]
    
    return (
        <div
            className={cn(
                'flex items-start gap-3 px-4 py-3 rounded-lg border shadow-lg backdrop-blur-sm',
                'animate-in slide-in-from-right-5 fade-in duration-200',
                colorMap[toast.type]
            )}
        >
            <Icon className="h-5 w-5 shrink-0 mt-0.5" />
            <p className="flex-1 text-sm font-medium text-text-primary">{toast.message}</p>
            <button
                onClick={onRemove}
                className="shrink-0 p-1 rounded hover:bg-white/10 transition-colors"
            >
                <X className="h-4 w-4" />
            </button>
        </div>
    )
}

/**
 * Toast container - render this once at the app root
 */
export function ToastContainer() {
    const { toasts, removeToast } = useToastStore()
    
    if (toasts.length === 0) return null
    
    return (
        <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm">
            {toasts.map((toast) => (
                <ToastItem
                    key={toast.id}
                    toast={toast}
                    onRemove={() => removeToast(toast.id)}
                />
            ))}
        </div>
    )
}

export default ToastContainer
