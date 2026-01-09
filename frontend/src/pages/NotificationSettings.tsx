/**
 * Notification Settings page - manage notification preferences.
 */

import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import {
    Bell, Mail, Smartphone, ArrowLeft, Save, Loader2,
    CheckCircle, AlertCircle, Info
} from 'lucide-react'
import { useNotifications } from '@/hooks'
import { Button, Input } from '@/components/ui'
import { cn } from '@/utils'
import type { NotificationPreferences, EmailFrequency } from '@/types'

const EMAIL_FREQUENCY_OPTIONS: { value: EmailFrequency; label: string; description: string }[] = [
    { value: 'immediate', label: 'Immediately', description: 'Receive emails as soon as notifications arrive' },
    { value: 'daily', label: 'Daily Digest', description: 'Receive a summary email once per day at 9 AM' },
    { value: 'weekly', label: 'Weekly Digest', description: 'Receive a summary email every Monday at 9 AM' },
    { value: 'never', label: 'Never', description: "Don't send email notifications" },
]

export default function NotificationSettings() {
    const { preferences, fetchPreferences, updatePreferences, isLoading } = useNotifications({
        autoFetch: true,
        enableWebSocket: false,
    })

    const [localPrefs, setLocalPrefs] = useState<NotificationPreferences | null>(null)
    const [isSaving, setIsSaving] = useState(false)
    const [saveStatus, setSaveStatus] = useState<'idle' | 'success' | 'error'>('idle')
    const [hasChanges, setHasChanges] = useState(false)

    // Sync local state with fetched preferences
    useEffect(() => {
        if (preferences) {
            setLocalPrefs(preferences)
        }
    }, [preferences])

    // Track changes
    useEffect(() => {
        if (localPrefs && preferences) {
            const changed = Object.keys(localPrefs).some(
                (key) => localPrefs[key as keyof NotificationPreferences] !== preferences[key as keyof NotificationPreferences]
            )
            setHasChanges(changed)
        }
    }, [localPrefs, preferences])

    const handleToggle = (key: keyof NotificationPreferences) => {
        if (localPrefs && typeof localPrefs[key] === 'boolean') {
            setLocalPrefs({ ...localPrefs, [key]: !localPrefs[key] })
        }
    }

    const handleFrequencyChange = (frequency: EmailFrequency) => {
        if (localPrefs) {
            setLocalPrefs({ ...localPrefs, email_frequency: frequency })
        }
    }

    const handleSave = async () => {
        if (!localPrefs) return

        setIsSaving(true)
        setSaveStatus('idle')

        try {
            await updatePreferences(localPrefs)
            setSaveStatus('success')
            setHasChanges(false)
            setTimeout(() => setSaveStatus('idle'), 3000)
        } catch (error) {
            console.error('Failed to save preferences:', error)
            setSaveStatus('error')
        } finally {
            setIsSaving(false)
        }
    }

    const handleReset = () => {
        if (preferences) {
            setLocalPrefs(preferences)
            setHasChanges(false)
        }
    }

    if (!localPrefs) {
        return (
            <div className="min-h-screen bg-background flex items-center justify-center">
                <Loader2 className="h-8 w-8 animate-spin text-text-muted" />
            </div>
        )
    }

    return (
        <div className="min-h-screen bg-background">
            <div className="max-w-2xl mx-auto px-4 py-8">
                {/* Header */}
                <div className="mb-8">
                    <Link
                        to="/notifications"
                        className="inline-flex items-center gap-2 text-body-sm text-text-muted hover:text-text-primary mb-4"
                    >
                        <ArrowLeft className="h-4 w-4" />
                        Back to notifications
                    </Link>
                    <h1 className="text-h2 font-bold text-text-primary">Notification Settings</h1>
                    <p className="text-text-muted mt-1">
                        Customize how and when you receive notifications
                    </p>
                </div>

                {/* Email Notifications Section */}
                <section className="bg-background-surface border border-border rounded-xl p-6 mb-6">
                    <div className="flex items-center gap-3 mb-6">
                        <div className="h-10 w-10 rounded-full bg-accent/10 flex items-center justify-center">
                            <Mail className="h-5 w-5 text-accent" />
                        </div>
                        <div>
                            <h2 className="text-h4 font-semibold text-text-primary">Email Notifications</h2>
                            <p className="text-body-sm text-text-muted">Control what emails you receive</p>
                        </div>
                    </div>

                    <div className="space-y-4">
                        {/* Email frequency */}
                        <div className="pb-4 border-b border-border">
                            <label className="text-body font-medium text-text-primary mb-3 block">
                                Email Frequency
                            </label>
                            <div className="grid gap-3">
                                {EMAIL_FREQUENCY_OPTIONS.map((option) => (
                                    <label
                                        key={option.value}
                                        className={cn(
                                            "flex items-start gap-3 p-3 rounded-lg border cursor-pointer transition-colors",
                                            localPrefs.email_frequency === option.value
                                                ? "border-accent bg-accent/5"
                                                : "border-border hover:border-text-muted"
                                        )}
                                    >
                                        <input
                                            type="radio"
                                            name="email_frequency"
                                            value={option.value}
                                            checked={localPrefs.email_frequency === option.value}
                                            onChange={() => handleFrequencyChange(option.value)}
                                            className="mt-1"
                                        />
                                        <div>
                                            <span className="text-body font-medium text-text-primary">
                                                {option.label}
                                            </span>
                                            <p className="text-body-sm text-text-muted mt-0.5">
                                                {option.description}
                                            </p>
                                        </div>
                                    </label>
                                ))}
                            </div>
                        </div>

                        {/* Individual email toggles */}
                        <div className="space-y-3">
                            <p className="text-body-sm text-text-muted mb-2">
                                Choose which notifications trigger emails:
                            </p>

                            <NotificationToggle
                                label="New job matches"
                                description="When you match with a new job opportunity"
                                checked={localPrefs.email_new_match}
                                onChange={() => handleToggle('email_new_match')}
                                disabled={localPrefs.email_frequency === 'never'}
                            />

                            <NotificationToggle
                                label="Profile views"
                                description="When a company views your profile"
                                checked={localPrefs.email_profile_viewed}
                                onChange={() => handleToggle('email_profile_viewed')}
                                disabled={localPrefs.email_frequency === 'never'}
                            />

                            <NotificationToggle
                                label="Company contact"
                                description="When a company reaches out to you"
                                checked={localPrefs.email_company_contact}
                                onChange={() => handleToggle('email_company_contact')}
                                disabled={localPrefs.email_frequency === 'never'}
                            />

                            <NotificationToggle
                                label="Weekly summary"
                                description="A weekly summary of your matches and activity"
                                checked={localPrefs.email_match_summary}
                                onChange={() => handleToggle('email_match_summary')}
                                disabled={localPrefs.email_frequency === 'never'}
                            />
                        </div>

                        {localPrefs.email_frequency === 'never' && (
                            <div className="flex items-start gap-2 p-3 bg-warning/10 border border-warning/20 rounded-lg mt-4">
                                <Info className="h-5 w-5 text-warning shrink-0 mt-0.5" />
                                <p className="text-body-sm text-warning">
                                    You won't receive any email notifications. You can still view notifications in the app.
                                </p>
                            </div>
                        )}
                    </div>
                </section>

                {/* Push Notifications Section */}
                <section className="bg-background-surface border border-border rounded-xl p-6 mb-6">
                    <div className="flex items-center gap-3 mb-6">
                        <div className="h-10 w-10 rounded-full bg-success/10 flex items-center justify-center">
                            <Smartphone className="h-5 w-5 text-success" />
                        </div>
                        <div>
                            <h2 className="text-h4 font-semibold text-text-primary">Push Notifications</h2>
                            <p className="text-body-sm text-text-muted">Browser and device notifications</p>
                        </div>
                    </div>

                    <NotificationToggle
                        label="Enable push notifications"
                        description="Receive instant notifications in your browser"
                        checked={localPrefs.push_enabled}
                        onChange={() => handleToggle('push_enabled')}
                    />

                    {localPrefs.push_enabled && (
                        <div className="mt-4 p-3 bg-background border border-border rounded-lg">
                            <p className="text-body-sm text-text-muted">
                                Push notifications are enabled. Make sure you've allowed notifications in your browser settings.
                            </p>
                        </div>
                    )}

                    {!localPrefs.push_enabled && (
                        <div className="mt-4 p-3 bg-text-muted/10 border border-border rounded-lg">
                            <p className="text-body-sm text-text-muted">
                                Enable push notifications to get instant alerts for important updates like new matches and messages.
                            </p>
                        </div>
                    )}
                </section>

                {/* In-App Notifications Section */}
                <section className="bg-background-surface border border-border rounded-xl p-6 mb-6">
                    <div className="flex items-center gap-3 mb-4">
                        <div className="h-10 w-10 rounded-full bg-text-muted/10 flex items-center justify-center">
                            <Bell className="h-5 w-5 text-text-muted" />
                        </div>
                        <div>
                            <h2 className="text-h4 font-semibold text-text-primary">In-App Notifications</h2>
                            <p className="text-body-sm text-text-muted">Notifications shown in the app</p>
                        </div>
                    </div>

                    <div className="p-3 bg-success/10 border border-success/20 rounded-lg flex items-start gap-2">
                        <CheckCircle className="h-5 w-5 text-success shrink-0 mt-0.5" />
                        <p className="text-body-sm text-success">
                            In-app notifications are always enabled. You'll see all notifications in the app's notification center.
                        </p>
                    </div>
                </section>

                {/* Save buttons */}
                <div className="flex items-center justify-between pt-6 border-t border-border">
                    <div className="flex items-center gap-2">
                        {saveStatus === 'success' && (
                            <span className="flex items-center gap-1 text-success text-body-sm">
                                <CheckCircle className="h-4 w-4" />
                                Settings saved
                            </span>
                        )}
                        {saveStatus === 'error' && (
                            <span className="flex items-center gap-1 text-danger text-body-sm">
                                <AlertCircle className="h-4 w-4" />
                                Failed to save
                            </span>
                        )}
                    </div>

                    <div className="flex items-center gap-3">
                        {hasChanges && (
                            <Button variant="ghost" onClick={handleReset}>
                                Reset
                            </Button>
                        )}
                        <Button
                            onClick={handleSave}
                            disabled={!hasChanges || isSaving}
                        >
                            {isSaving ? (
                                <>
                                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                                    Saving...
                                </>
                            ) : (
                                <>
                                    <Save className="h-4 w-4 mr-2" />
                                    Save Changes
                                </>
                            )}
                        </Button>
                    </div>
                </div>
            </div>
        </div>
    )
}

// Toggle component for notification settings
interface NotificationToggleProps {
    label: string
    description: string
    checked: boolean
    onChange: () => void
    disabled?: boolean
}

function NotificationToggle({ label, description, checked, onChange, disabled }: NotificationToggleProps) {
    return (
        <label
            className={cn(
                "flex items-center justify-between p-3 rounded-lg transition-colors cursor-pointer",
                disabled ? "opacity-50 cursor-not-allowed" : "hover:bg-white/5"
            )}
        >
            <div>
                <span className="text-body font-medium text-text-primary">{label}</span>
                <p className="text-body-sm text-text-muted">{description}</p>
            </div>
            <button
                type="button"
                role="switch"
                aria-checked={checked}
                disabled={disabled}
                onClick={(e) => {
                    e.preventDefault()
                    if (!disabled) onChange()
                }}
                className={cn(
                    "relative h-6 w-11 rounded-full transition-colors",
                    checked ? "bg-accent" : "bg-text-muted/30",
                    disabled && "cursor-not-allowed"
                )}
            >
                <span
                    className={cn(
                        "absolute top-0.5 h-5 w-5 rounded-full bg-white shadow-sm transition-transform",
                        checked ? "left-[22px]" : "left-0.5"
                    )}
                />
            </button>
        </label>
    )
}
