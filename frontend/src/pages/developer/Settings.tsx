import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Save, Github, Shield, Bell, Trash2, RefreshCw, AlertTriangle, User } from 'lucide-react'
import { Button, Card, Input, Textarea, Select, Badge, Modal } from '@/components/ui'
import { useDeveloperProfile, useUpdateDeveloperProfile, useReanalyzeDeveloper, useAuth } from '@/hooks'
import { useQueryClient } from '@tanstack/react-query'
import { useAuthStore } from '@/stores/authStore'
import { authApi } from '@/api'
import { useNavigate } from 'react-router-dom'

const profileSchema = z.object({
    full_name: z.string().optional(),
    bio: z.string().max(500).optional(),
    location: z.string().optional(),
    website: z.string().url().optional().or(z.literal('')),
})

type ProfileForm = z.infer<typeof profileSchema>

export default function DeveloperSettings() {
    const [activeTab, setActiveTab] = useState<'profile' | 'preferences' | 'privacy' | 'github' | 'account'>('profile')
    const { data: profile, isLoading } = useDeveloperProfile()
    const { mutate: updateProfile, isPending: isUpdating } = useUpdateDeveloperProfile()
    const { mutate: reanalyze, isPending: isReanalyzing } = useReanalyzeDeveloper()
    const { user } = useAuthStore()
    const { logout } = useAuth() // Use useAuth hook for proper logout
    const { refetch: refetchProfile } = useDeveloperProfile()
    const queryClient = useQueryClient()
    const navigate = useNavigate()
    const [isDisconnecting, setIsDisconnecting] = useState(false)
    const [isConnecting, setIsConnecting] = useState(false)

    // Delete account state
    const [showDeleteModal, setShowDeleteModal] = useState(false)
    const [deleteStep, setDeleteStep] = useState<1 | 2>(1)
    const [deletePassword, setDeletePassword] = useState('')
    const [isDeleting, setIsDeleting] = useState(false)
    const [deleteError, setDeleteError] = useState('')

    const handleDisconnect = async () => {
        try {
            setIsDisconnecting(true)
            await authApi.disconnectGithub()
            // Reset developer-related query cache so UI reflects the disconnected state
            queryClient.resetQueries({ queryKey: ['developer'] })
            queryClient.resetQueries({ queryKey: ['repositories'] })
            queryClient.resetQueries({ queryKey: ['matches'] })
            await refetchProfile()
        } catch (error) {
            console.error('Failed to disconnect GitHub', error)
        } finally {
            setIsDisconnecting(false)
        }
    }

    const handleConnect = async () => {
        try {
            setIsConnecting(true)
            const { authorization_url } = await authApi.getGitHubAuthUrl()
            window.location.href = authorization_url
        } catch (error) {
            console.error('Failed to get GitHub auth URL', error)
        } finally {
            setIsConnecting(false)
        }
    }

    const handleDeleteAccount = async () => {
        if (!deletePassword) {
            setDeleteError('Please enter your password')
            return
        }

        try {
            setIsDeleting(true)
            setDeleteError('')
            await authApi.deleteAccount(deletePassword)
            // Clear auth state and redirect to login
            logout()
            navigate('/login', { replace: true })
        } catch (err) {
            const error = err as { response?: { status?: number; data?: { error?: string } } }
            if (error.response?.status && error.response.status >= 500) {
                setDeleteError('Server error. Please try again later.')
            } else {
                setDeleteError(error.response?.data?.error || 'Failed to delete account. Please try again.')
            }
        } finally {
            setIsDeleting(false)
        }
    }

    const resetDeleteModal = () => {
        setShowDeleteModal(false)
        setDeleteStep(1)
        setDeletePassword('')
        setDeleteError('')
    }

    const {
        register,
        handleSubmit,
        formState: { errors },
    } = useForm<ProfileForm>({
        resolver: zodResolver(profileSchema),
        defaultValues: {
            full_name: profile?.full_name || '',
            bio: profile?.bio || '',
            location: profile?.location || '',
            website: profile?.website || '',
        },
    })

    const onSubmit = (data: ProfileForm) => {
        updateProfile(data)
    }

    const tabs = [
        { id: 'profile', label: 'Profile', icon: Save },
        { id: 'preferences', label: 'Job Preferences', icon: Bell },
        { id: 'privacy', label: 'Privacy', icon: Shield },
        { id: 'github', label: 'GitHub', icon: Github },
        { id: 'account', label: 'Account', icon: User },
    ]

    if (isLoading) {
        return <div className="animate-pulse space-y-4">
            <div className="h-12 bg-background-surface-hover rounded-lg" />
            <div className="h-64 bg-background-surface-hover rounded-xl" />
        </div>
    }

    return (
        <div className="space-y-6">
            <div>
                <h1 className="text-h2 mb-2">Settings</h1>
                <p className="text-text-secondary">Manage your profile and preferences</p>
            </div>

            {/* Tab Navigation */}
            <div className="flex gap-2 border-b border-border pb-2">
                {tabs.map((tab) => (
                    <button
                        key={tab.id}
                        onClick={() => setActiveTab(tab.id as typeof activeTab)}
                        className={`flex items-center gap-2 px-4 py-2 rounded-lg transition-colors ${activeTab === tab.id
                            ? 'bg-accent text-white'
                            : 'text-text-secondary hover:text-text-primary hover:bg-white/5'
                            }`}
                    >
                        <tab.icon className="h-4 w-4" />
                        {tab.label}
                    </button>
                ))}
            </div>

            {/* Profile Tab */}
            {activeTab === 'profile' && (
                <Card>
                    <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
                        <Input
                            label="Full Name"
                            {...register('full_name')}
                            error={errors.full_name?.message}
                        />
                        <Textarea
                            label="Bio"
                            {...register('bio')}
                            error={errors.bio?.message}
                            helperText="Brief description about yourself (max 500 characters)"
                        />
                        <div className="grid md:grid-cols-2 gap-6">
                            <Input
                                label="Location"
                                {...register('location')}
                                error={errors.location?.message}
                                placeholder="e.g., San Francisco, CA"
                            />
                            <Input
                                label="Website"
                                {...register('website')}
                                error={errors.website?.message}
                                placeholder="https://..."
                            />
                        </div>
                        <Button type="submit" isLoading={isUpdating}>
                            <Save className="h-4 w-4" />
                            Save Changes
                        </Button>
                    </form>
                </Card>
            )}

            {/* Job Preferences Tab */}
            {activeTab === 'preferences' && (
                <Card>
                    <div className="space-y-6">
                        <div className="flex items-center justify-between p-4 bg-background-surface-hover rounded-xl">
                            <div>
                                <h4 className="font-medium">Looking for a job</h4>
                                <p className="text-body-sm text-text-muted">
                                    Turn this on to be visible to companies
                                </p>
                            </div>
                            <button
                                onClick={() => updateProfile({ looking_for_job: !profile?.looking_for_job })}
                                className={`relative w-14 h-7 rounded-full transition-colors ${profile?.looking_for_job ? 'bg-success' : 'bg-background-surface'
                                    }`}
                            >
                                <span
                                    className={`absolute top-1 h-5 w-5 rounded-full bg-white transition-all ${profile?.looking_for_job ? 'left-8' : 'left-1'
                                        }`}
                                />
                            </button>
                        </div>

                        <Select
                            label="Remote Preference"
                            options={[
                                { value: 'required', label: 'Remote Required' },
                                { value: 'preferred', label: 'Remote Preferred' },
                                { value: 'no_preference', label: 'No Preference' },
                            ]}
                            value={profile?.remote_preference || 'no_preference'}
                            onValueChange={(value) => updateProfile({ remote_preference: value as 'required' | 'preferred' | 'no_preference' })}
                        />

                        <div className="grid md:grid-cols-3 gap-4">
                            <Input
                                label="Min Salary"
                                type="number"
                                defaultValue={profile?.expected_salary_min || ''}
                                onBlur={(e) => updateProfile({ expected_salary_min: parseInt(e.target.value) || null })}
                            />
                            <Input
                                label="Max Salary"
                                type="number"
                                defaultValue={profile?.expected_salary_max || ''}
                                onBlur={(e) => updateProfile({ expected_salary_max: parseInt(e.target.value) || null })}
                            />
                            <Select
                                label="Currency"
                                options={[
                                    { value: 'USD', label: 'USD' },
                                    { value: 'EUR', label: 'EUR' },
                                    { value: 'GBP', label: 'GBP' },
                                    { value: 'INR', label: 'INR' },
                                ]}
                                value={profile?.salary_currency || 'USD'}
                                onValueChange={(value) => updateProfile({ salary_currency: value })}
                            />
                        </div>

                        <div>
                            <label className="block text-body-sm font-medium mb-2">Preferred Locations</label>
                            <div className="flex flex-wrap gap-2">
                                {profile?.preferred_locations?.map((loc, i) => (
                                    <Badge key={i} variant="default">{loc}</Badge>
                                ))}
                                <Badge variant="outline" className="cursor-pointer hover:bg-white/5">
                                    + Add Location
                                </Badge>
                            </div>
                        </div>
                    </div>
                </Card>
            )}

            {/* Privacy Tab */}
            {activeTab === 'privacy' && (
                <Card>
                    <div className="space-y-6">
                        <div>
                            <h4 className="font-medium mb-4">Profile Visibility</h4>
                            <div className="space-y-3">
                                {[
                                    { value: 'public', label: 'Public', desc: 'Anyone can view your profile' },
                                    { value: 'matched_only', label: 'Matched Only', desc: 'Only companies you match with can see your profile' },
                                    { value: 'private', label: 'Private', desc: 'Only you can see your profile' },
                                ].map((option) => (
                                    <label
                                        key={option.value}
                                        className={`flex items-start gap-3 p-4 border rounded-xl cursor-pointer transition-colors ${profile?.profile_visibility === option.value
                                            ? 'border-accent bg-accent/5'
                                            : 'border-border hover:border-border-hover'
                                            }`}
                                    >
                                        <input
                                            type="radio"
                                            name="visibility"
                                            checked={profile?.profile_visibility === option.value}
                                            onChange={() => updateProfile({ profile_visibility: option.value as 'public' | 'matched_only' | 'private' })}
                                            className="mt-1"
                                        />
                                        <div>
                                            <p className="font-medium">{option.label}</p>
                                            <p className="text-body-sm text-text-muted">{option.desc}</p>
                                        </div>
                                    </label>
                                ))}
                            </div>
                        </div>

                        <div className="flex items-center justify-between p-4 bg-background-surface-hover rounded-xl">
                            <div>
                                <h4 className="font-medium">Allow Direct Contact</h4>
                                <p className="text-body-sm text-text-muted">
                                    Let companies message you directly
                                </p>
                            </div>
                            <button
                                onClick={() => updateProfile({ allow_contact: !profile?.allow_contact })}
                                className={`relative w-14 h-7 rounded-full transition-colors ${profile?.allow_contact ? 'bg-success' : 'bg-background-surface'
                                    }`}
                            >
                                <span
                                    className={`absolute top-1 h-5 w-5 rounded-full bg-white transition-all ${profile?.allow_contact ? 'left-8' : 'left-1'
                                        }`}
                                />
                            </button>
                        </div>
                    </div>
                </Card>
            )}

            {/* GitHub Tab */}
            {activeTab === 'github' && (
                <Card>
                    <div className="space-y-6">
                        {profile?.github_username ? (
                            <>
                                <div className="flex items-center gap-4 p-4 bg-success/10 border border-success/30 rounded-xl">
                                    <div className="h-12 w-12 bg-success/20 rounded-full flex items-center justify-center">
                                        <Github className="h-6 w-6 text-success" />
                                    </div>
                                    <div>
                                        <p className="font-medium text-success">GitHub Connected</p>
                                        <p className="text-body-sm text-text-secondary">@{profile.github_username}</p>
                                    </div>
                                </div>

                                <div className="grid md:grid-cols-2 gap-4">
                                    <div className="p-4 border border-border rounded-xl">
                                        <p className="text-body-sm text-text-muted">Last Synced</p>
                                        <p className="font-medium">
                                            {profile.analysis_date
                                                ? new Date(profile.analysis_date).toLocaleDateString()
                                                : 'Never'}
                                        </p>
                                    </div>
                                    <div className="p-4 border border-border rounded-xl">
                                        <p className="text-body-sm text-text-muted">Repositories</p>
                                        <p className="font-medium">{profile.total_repositories}</p>
                                    </div>
                                </div>

                                <Button onClick={() => reanalyze()} isLoading={isReanalyzing}>
                                    <RefreshCw className="h-4 w-4" />
                                    Re-analyze Repositories
                                </Button>

                                <div className="pt-6 border-t border-border">
                                    <Button
                                        variant="ghost"
                                        className="text-danger hover:bg-danger/10"
                                        onClick={handleDisconnect}
                                        isLoading={isDisconnecting}
                                    >
                                        <Trash2 className="h-4 w-4" />
                                        Disconnect GitHub
                                    </Button>
                                </div>
                            </>
                        ) : (
                            <div className="text-center py-8">
                                <div className="h-16 w-16 bg-background-surface-hover rounded-full flex items-center justify-center mx-auto mb-4">
                                    <Github className="h-8 w-8 text-text-muted" />
                                </div>
                                <h3 className="text-h4 mb-2">GitHub not connected</h3>
                                <p className="text-text-secondary mb-4">
                                    Connect your GitHub to get your repositories analyzed
                                </p>
                                <Button onClick={handleConnect} isLoading={isConnecting}>
                                    <Github className="h-4 w-4" />
                                    Connect GitHub
                                </Button>
                            </div>
                        )}
                    </div>
                </Card>
            )}

            {/* Account Tab */}
            {activeTab === 'account' && (
                <div className="space-y-6">
                    {/* Account Info */}
                    <Card>
                        <div className="space-y-4">
                            <h4 className="font-medium text-lg">Account Information</h4>
                            <div className="grid md:grid-cols-2 gap-4">
                                <div className="p-4 border border-border rounded-xl">
                                    <p className="text-body-sm text-text-muted">Email Address</p>
                                    <p className="font-medium">{user?.email}</p>
                                </div>
                                <div className="p-4 border border-border rounded-xl">
                                    <p className="text-body-sm text-text-muted">Account Type</p>
                                    <p className="font-medium capitalize">{user?.user_type || 'Developer'}</p>
                                </div>
                                <div className="p-4 border border-border rounded-xl">
                                    <p className="text-body-sm text-text-muted">Member Since</p>
                                    <p className="font-medium">
                                        {user?.created_at
                                            ? new Date(user.created_at).toLocaleDateString('en-US', {
                                                year: 'numeric',
                                                month: 'long',
                                                day: 'numeric'
                                            })
                                            : 'N/A'}
                                    </p>
                                </div>
                                <div className="p-4 border border-border rounded-xl">
                                    <p className="text-body-sm text-text-muted">Email Verified</p>
                                    <p className="font-medium">
                                        {user?.is_email_verified ? (
                                            <span className="text-success">Verified</span>
                                        ) : (
                                            <span className="text-warning">Not Verified</span>
                                        )}
                                    </p>
                                </div>
                            </div>
                        </div>
                    </Card>

                    {/* Danger Zone */}
                    <Card className="border-danger/30 bg-danger/5">
                        <div className="space-y-4">
                            <div className="flex items-center gap-3">
                                <div className="h-10 w-10 rounded-full bg-danger/20 flex items-center justify-center">
                                    <AlertTriangle className="h-5 w-5 text-danger" />
                                </div>
                                <div>
                                    <h4 className="font-medium text-lg text-danger">Danger Zone</h4>
                                    <p className="text-body-sm text-text-muted">Irreversible actions</p>
                                </div>
                            </div>

                            <div className="p-4 border border-danger/30 rounded-xl bg-background-surface">
                                <div className="flex items-start justify-between gap-4">
                                    <div>
                                        <h5 className="font-medium mb-1">Delete Account</h5>
                                        <p className="text-body-sm text-text-muted">
                                            Permanently delete your account and all associated data. This action cannot be undone.
                                        </p>
                                    </div>
                                    <Button
                                        variant="ghost"
                                        className="text-danger hover:bg-danger/10 whitespace-nowrap"
                                        onClick={() => setShowDeleteModal(true)}
                                    >
                                        <Trash2 className="h-4 w-4" />
                                        Delete Account
                                    </Button>
                                </div>
                            </div>
                        </div>
                    </Card>
                </div>
            )}

            {/* Delete Account Confirmation Modal */}
            <Modal
                open={showDeleteModal}
                onOpenChange={(open) => {
                    if (!open) resetDeleteModal()
                    else setShowDeleteModal(open)
                }}
                title="Delete Account"
                size="md"
            >
                {deleteStep === 1 ? (
                    <div className="space-y-6">
                        <div className="p-4 bg-danger/10 border border-danger/30 rounded-xl">
                            <div className="flex items-start gap-3">
                                <AlertTriangle className="h-6 w-6 text-danger flex-shrink-0 mt-0.5" />
                                <div>
                                    <h4 className="font-semibold text-danger mb-2">Warning: This action is irreversible</h4>
                                    <p className="text-body-sm text-text-secondary">
                                        Once you delete your account, there is no going back. Please be certain.
                                    </p>
                                </div>
                            </div>
                        </div>

                        <div className="space-y-3">
                            <h5 className="font-medium">The following data will be permanently deleted:</h5>
                            <ul className="space-y-2 text-body-sm text-text-secondary">
                                <li className="flex items-center gap-2">
                                    <div className="h-1.5 w-1.5 rounded-full bg-danger" />
                                    Your developer profile and all personal information
                                </li>
                                <li className="flex items-center gap-2">
                                    <div className="h-1.5 w-1.5 rounded-full bg-danger" />
                                    All analyzed repositories and code insights
                                </li>
                                <li className="flex items-center gap-2">
                                    <div className="h-1.5 w-1.5 rounded-full bg-danger" />
                                    Your skills assessment and developer metrics
                                </li>
                                <li className="flex items-center gap-2">
                                    <div className="h-1.5 w-1.5 rounded-full bg-danger" />
                                    All job matches and company connections
                                </li>
                                <li className="flex items-center gap-2">
                                    <div className="h-1.5 w-1.5 rounded-full bg-danger" />
                                    Message history with companies
                                </li>
                                <li className="flex items-center gap-2">
                                    <div className="h-1.5 w-1.5 rounded-full bg-danger" />
                                    GitHub connection and OAuth tokens
                                </li>
                            </ul>
                        </div>

                        <div className="p-4 bg-background-surface-hover rounded-xl">
                            <p className="text-body-sm text-text-muted">
                                <strong className="text-text-primary">Note:</strong> This will NOT delete your GitHub repositories
                                or any data stored on GitHub. Only your RepoRecruit account data will be removed.
                            </p>
                        </div>

                        <div className="flex gap-3 pt-2">
                            <Button
                                variant="ghost"
                                className="flex-1"
                                onClick={resetDeleteModal}
                            >
                                Cancel
                            </Button>
                            <Button
                                variant="primary"
                                className="flex-1 bg-danger hover:bg-danger/90"
                                onClick={() => setDeleteStep(2)}
                            >
                                I understand, continue
                            </Button>
                        </div>
                    </div>
                ) : (
                    <div className="space-y-6">
                        <div className="p-4 bg-danger/10 border border-danger/30 rounded-xl">
                            <div className="flex items-start gap-3">
                                <AlertTriangle className="h-6 w-6 text-danger flex-shrink-0 mt-0.5" />
                                <div>
                                    <h4 className="font-semibold text-danger mb-2">Final Confirmation</h4>
                                    <p className="text-body-sm text-text-secondary">
                                        Enter your password to confirm account deletion for <strong>{user?.email}</strong>
                                    </p>
                                </div>
                            </div>
                        </div>

                        <div className="space-y-4">
                            <Input
                                type="password"
                                label="Enter your password"
                                placeholder="••••••••"
                                value={deletePassword}
                                onChange={(e) => {
                                    setDeletePassword(e.target.value)
                                    setDeleteError('')
                                }}
                                error={deleteError}
                            />
                        </div>

                        <div className="flex gap-3 pt-2">
                            <Button
                                variant="ghost"
                                className="flex-1"
                                onClick={() => setDeleteStep(1)}
                                disabled={isDeleting}
                            >
                                Go Back
                            </Button>
                            <Button
                                variant="primary"
                                className="flex-1 bg-danger hover:bg-danger/90"
                                onClick={handleDeleteAccount}
                                isLoading={isDeleting}
                                disabled={!deletePassword}
                            >
                                <Trash2 className="h-4 w-4" />
                                Delete My Account
                            </Button>
                        </div>
                    </div>
                )}
            </Modal>
        </div>
    )
}
