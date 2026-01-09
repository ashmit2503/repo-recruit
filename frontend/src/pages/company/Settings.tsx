import { useState, useRef, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Save, Upload, Trash2, AlertTriangle } from 'lucide-react'
import { Button, Card, Input, Textarea, Avatar, Modal } from '@/components/ui'
import { useCompanyProfile, useUpdateCompanyProfile, useUploadCompanyLogo, useAuth } from '@/hooks'
import { useAuthStore } from '@/stores/authStore'
import { authApi } from '@/api'
import { useNavigate } from 'react-router-dom'

const schema = z.object({
    name: z.string().min(1, 'Name is required'),
    website: z.preprocess((val) => {
        if (typeof val === 'string') {
            const s = val.trim()
            if (s === '') return ''
            return /^https?:\/\//i.test(s) ? s : `https://${s}`
        }
        return val
    }, z.union([z.string().url(), z.literal('')])).optional(),
    description: z.string().max(1000).optional(),
    industry: z.string().optional(),
    headquarters: z.string().optional(),
    size: z.enum(['startup', 'small', 'medium', 'large', 'enterprise']).optional(),
    founded_year: z.number().int().optional().nullable(),
    linkedin_url: z.string().url().optional().or(z.literal('')),
    twitter_url: z.string().url().optional().or(z.literal('')),
    github_url: z.string().url().optional().or(z.literal('')),
    contact_email: z.string().email().optional().or(z.literal('')),
    allow_direct_messages: z.boolean().optional(),
})

type FormValues = z.infer<typeof schema>

export default function CompanySettings() {
    const { data: profile, isLoading } = useCompanyProfile()
    const update = useUpdateCompanyProfile()
    const upload = useUploadCompanyLogo()
    const { user } = useAuthStore()
    const { logout } = useAuth() // Use useAuth hook for proper logout
    const navigate = useNavigate()
    const fileInputRef = useRef<HTMLInputElement | null>(null)

    // Delete account state
    const [showDeleteModal, setShowDeleteModal] = useState(false)
    const [deleteStep, setDeleteStep] = useState<1 | 2>(1)
    const [deletePassword, setDeletePassword] = useState('')
    const [isDeleting, setIsDeleting] = useState(false)
    const [deleteError, setDeleteError] = useState('')

    const handleDeleteAccount = async () => {
        if (!deletePassword) {
            setDeleteError('Please enter your password')
            return
        }

        try {
            setIsDeleting(true)
            setDeleteError('')
            await authApi.deleteAccount(deletePassword)
            // Clear auth state and redirect to login (logout handles this)
            logout()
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

    const { register, handleSubmit, formState: { errors }, reset } = useForm<FormValues>({
        resolver: zodResolver(schema),
        defaultValues: {
            name: '',
            website: '',
            description: '',
            industry: '',
            headquarters: '',
            size: undefined,
            founded_year: undefined,
            linkedin_url: '',
            twitter_url: '',
            github_url: '',
            contact_email: '',
            allow_direct_messages: false,
        },
    })

    useEffect(() => {
        if (!profile) return
        reset({
            name: profile.name || '',
            website: profile.website || '',
            description: profile.description || '',
            industry: profile.industry || '',
            headquarters: profile.headquarters || '',
            size: profile.size || undefined,
            founded_year: profile.founded_year || undefined,
            linkedin_url: profile.linkedin_url || '',
            twitter_url: profile.twitter_url || '',
            github_url: profile.github_url || '',
            contact_email: profile.contact_email || '',
            allow_direct_messages: profile.allow_direct_messages || false,
        })
    }, [profile, reset])

    const onSubmit = (data: FormValues) => {
        update.mutate(data)
    }

    const handleLogoChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (!file) return
        upload.mutate(file)
    }

    if (isLoading) {
        return <div className="animate-pulse space-y-4">
            <div className="h-12 bg-background-surface-hover rounded-lg" />
            <div className="h-64 bg-background-surface-hover rounded-xl" />
        </div>
    }

    return (
        <div className="space-y-6">
            <div>
                <h1 className="text-h2">Company Settings</h1>
                <p className="text-text-secondary">Manage your company profile and contact settings</p>
            </div>

            <Card>
                <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
                    <div className="flex items-center gap-6">
                        <div>
                            <Avatar src={profile?.logo || null} fallback={profile?.name || 'C'} size="lg" />
                        </div>
                        <div>
                            <input ref={fileInputRef} type="file" accept="image/*" onChange={handleLogoChange} className="hidden" />
                            <Button type="button" variant="ghost" className="flex items-center gap-2" onClick={() => fileInputRef.current?.click()}>
                                <Upload className="h-4 w-4" /> Upload Logo
                            </Button>
                            {upload.isPending && <span className="text-body-sm text-text-muted ml-2">Uploading...</span>}
                            <p className="text-body-sm text-text-muted mt-2">Recommended: 256x256 PNG</p>
                        </div>
                    </div>

                    <Input label="Company Name" {...register('name')} error={errors.name?.message} />
                    <Input label="Website" {...register('website')} error={errors.website?.message} />
                    <Textarea label="Description" {...register('description')} error={errors.description?.message} />

                    <div className="grid md:grid-cols-2 gap-4">
                        <Input label="Industry" {...register('industry')} error={errors.industry?.message} />
                        <Input label="Headquarters" {...register('headquarters')} error={errors.headquarters?.message} />
                    </div>

                    <div className="grid md:grid-cols-3 gap-4">
                        <Input label="Company Size" {...register('size')} />
                        <Input label="Founded Year" type="number" {...register('founded_year', { valueAsNumber: true })} />
                        <Input label="Contact Email" {...register('contact_email')} error={errors.contact_email?.message} />
                    </div>

                    <div className="grid md:grid-cols-3 gap-4">
                        <Input label="LinkedIn URL" {...register('linkedin_url')} />
                        <Input label="Twitter URL" {...register('twitter_url')} />
                        <Input label="GitHub URL" {...register('github_url')} />
                    </div>

                    <div className="flex items-center gap-4">
                        <Button type="submit" isLoading={update.isPending}>
                            <Save className="h-4 w-4" /> Save Changes
                        </Button>
                    </div>
                </form>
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
                                <h5 className="font-medium mb-1">Delete Company Account</h5>
                                <p className="text-body-sm text-text-muted">
                                    Permanently delete your company account and all associated data. This action cannot be undone.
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

            {/* Delete Account Confirmation Modal */}
            <Modal
                open={showDeleteModal}
                onOpenChange={(open) => {
                    if (!open) resetDeleteModal()
                    else setShowDeleteModal(open)
                }}
                title="Delete Company Account"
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
                                        Once you delete your company account, there is no going back. Please be certain.
                                    </p>
                                </div>
                            </div>
                        </div>

                        <div className="space-y-3">
                            <h5 className="font-medium">The following data will be permanently deleted:</h5>
                            <ul className="space-y-2 text-body-sm text-text-secondary">
                                <li className="flex items-center gap-2">
                                    <div className="h-1.5 w-1.5 rounded-full bg-danger" />
                                    Your company profile and all business information
                                </li>
                                <li className="flex items-center gap-2">
                                    <div className="h-1.5 w-1.5 rounded-full bg-danger" />
                                    All job postings (active and archived)
                                </li>
                                <li className="flex items-center gap-2">
                                    <div className="h-1.5 w-1.5 rounded-full bg-danger" />
                                    All developer matches and candidate shortlists
                                </li>
                                <li className="flex items-center gap-2">
                                    <div className="h-1.5 w-1.5 rounded-full bg-danger" />
                                    Message history with developers
                                </li>
                                <li className="flex items-center gap-2">
                                    <div className="h-1.5 w-1.5 rounded-full bg-danger" />
                                    Company logo and uploaded assets
                                </li>
                                <li className="flex items-center gap-2">
                                    <div className="h-1.5 w-1.5 rounded-full bg-danger" />
                                    Team member access and permissions
                                </li>
                            </ul>
                        </div>

                        <div className="p-4 bg-background-surface-hover rounded-xl">
                            <p className="text-body-sm text-text-muted">
                                <strong className="text-text-primary">Note:</strong> Developers who have matched with your company
                                will still retain their own data. Only your company's data will be removed.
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
                                        Enter your password to confirm account deletion for <strong>{profile?.name || user?.email}</strong>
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
