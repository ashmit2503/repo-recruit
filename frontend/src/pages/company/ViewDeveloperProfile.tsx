import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
    Github, MapPin, Globe, Star, ExternalLink, Mail, ArrowLeft,
    Briefcase, Code, TrendingUp, Send, CheckCircle, AlertCircle
} from 'lucide-react'
import { Button, Card, Avatar, SkeletonProfile, Modal, Input } from '@/components/ui'
import { ScoreGauge, LanguageBar } from '@/components/charts'
import { useDeveloperById, useContactDeveloperDirectly } from '@/hooks'
import { capitalizeFirst, formatNumber } from '@/utils'

export default function ViewDeveloperProfile() {
    const { developerId } = useParams<{ developerId: string }>()
    const { data: profile, isLoading, error } = useDeveloperById(parseInt(developerId || '0'))
    const { mutate: sendContact, isPending: isSending } = useContactDeveloperDirectly()

    const [contactOpen, setContactOpen] = useState(false)
    const [contactSubject, setContactSubject] = useState('')
    const [contactBody, setContactBody] = useState('')
    const [contactSent, setContactSent] = useState(false)
    const [contactError, setContactError] = useState('')

    const handleContact = () => {
        if (!contactSubject.trim() || !contactBody.trim()) {
            setContactError('Please fill in both subject and message')
            return
        }

        setContactError('')
        sendContact({
            developerId: parseInt(developerId || '0'),
            message: { subject: contactSubject, body: contactBody }
        }, {
            onSuccess: () => {
                setContactSent(true)
                setTimeout(() => {
                    setContactOpen(false)
                    setContactSent(false)
                    setContactSubject('')
                    setContactBody('')
                }, 2000)
            },
            onError: (err: unknown) => {
                const error = err as { response?: { status?: number; data?: { error?: string } } }
                let message: string
                if (error?.response?.status && error.response.status >= 500) {
                    message = 'Server error. Please try again later.'
                } else {
                    message = error?.response?.data?.error || 'Failed to send message. Please try again.'
                }
                setContactError(message)
            }
        })
    }

    const openContactModal = () => {
        setContactSent(false)
        setContactError('')
        setContactOpen(true)
    }

    if (isLoading) {
        return <SkeletonProfile />
    }

    if (error || !profile) {
        return (
            <div className="space-y-6">
                <div className="flex items-center gap-4">
                    <Link to="/company/search">
                        <Button variant="ghost" size="sm">
                            <ArrowLeft className="h-4 w-4" />
                            Back
                        </Button>
                    </Link>
                </div>
                <Card className="text-center py-12">
                    <div className="h-16 w-16 bg-danger/10 rounded-full flex items-center justify-center mx-auto mb-4">
                        <Briefcase className="h-8 w-8 text-danger" />
                    </div>
                    <h3 className="text-h4 mb-2">Profile Not Found</h3>
                    <p className="text-text-secondary max-w-md mx-auto">
                        This developer profile could not be found or is not available for viewing.
                    </p>
                </Card>
            </div>
        )
    }

    const experienceLabel = profile.experience_level
        ? capitalizeFirst(profile.experience_level)
        : 'Unknown'

    const specializationLabel = profile.specialization
        ? capitalizeFirst(profile.specialization)
        : 'Unknown'

    return (
        <div className="space-y-6">
            {/* Back Button */}
            <div className="flex items-center gap-4">
                <Link to="/company/search">
                    <Button variant="ghost" size="sm">
                        <ArrowLeft className="h-4 w-4" />
                        Back to Search
                    </Button>
                </Link>
            </div>

            {/* Profile Header */}
            <Card className="flex flex-col md:flex-row gap-6">
                <Avatar
                    src={profile.github_avatar_url}
                    fallback={profile.full_name || profile.github_username || 'D'}
                    size="xl"
                />
                <div className="flex-1">
                    <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
                        <div>
                            <h1 className="text-h2 mb-1">
                                {profile.full_name || profile.github_username || 'Developer'}
                            </h1>
                            {profile.github_username && (
                                <a
                                    href={profile.github_profile_url || `https://github.com/${profile.github_username}`}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="inline-flex items-center gap-1 text-text-secondary hover:text-accent font-mono"
                                >
                                    <Github className="h-4 w-4" />
                                    @{profile.github_username}
                                    <ExternalLink className="h-3 w-3" />
                                </a>
                            )}
                        </div>
                        <Button onClick={openContactModal}>
                            <Mail className="h-4 w-4" />
                            Contact Developer
                        </Button>
                    </div>

                    {profile.bio && (
                        <p className="text-text-secondary mt-4">{profile.bio}</p>
                    )}

                    <div className="flex flex-wrap gap-4 mt-4 text-body-sm text-text-muted">
                        {profile.location && (
                            <span className="flex items-center gap-1">
                                <MapPin className="h-4 w-4" />
                                {profile.location}
                            </span>
                        )}
                        {profile.website && (
                            <a
                                href={profile.website}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="flex items-center gap-1 hover:text-accent"
                            >
                                <Globe className="h-4 w-4" />
                                Website
                            </a>
                        )}
                    </div>
                </div>
            </Card>

            {/* Stats Overview */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                <Card padding="sm" className="text-center">
                    <ScoreGauge score={profile.overall_score || 0} size="sm" />
                    <p className="text-body-sm text-text-muted mt-2">Overall Score</p>
                </Card>
                <Card padding="sm" className="flex flex-col items-center justify-center">
                    <div className="flex items-baseline gap-1 mb-1">
                        <Star className="h-5 w-5 text-warning fill-current" />
                        <span className="text-h3 font-bold">{formatNumber(profile.total_stars || 0)}</span>
                    </div>
                    <p className="text-body-sm text-text-muted">Total Stars</p>
                </Card>
                <Card padding="sm" className="flex flex-col items-center justify-center">
                    <div className="text-h3 font-bold text-accent mb-1">
                        {profile.total_repositories || 0}
                    </div>
                    <p className="text-body-sm text-text-muted">Repositories</p>
                </Card>
                <Card padding="sm" className="flex flex-col items-center justify-center">
                    <div className="text-h3 font-bold mb-1">
                        {formatNumber(profile.total_commits || 0)}
                    </div>
                    <p className="text-body-sm text-text-muted">Total Commits</p>
                </Card>
            </div>

            {/* Developer Info Cards */}
            <div className="grid md:grid-cols-3 gap-4">
                <Card className="flex items-start gap-3">
                    <div className="h-10 w-10 bg-accent/20 rounded-xl flex items-center justify-center shrink-0">
                        <Briefcase className="h-5 w-5 text-accent" />
                    </div>
                    <div>
                        <p className="text-body-sm text-text-muted">Experience Level</p>
                        <p className="font-medium">{experienceLabel}</p>
                    </div>
                </Card>
                <Card className="flex items-start gap-3">
                    <div className="h-10 w-10 bg-accent/20 rounded-xl flex items-center justify-center shrink-0">
                        <Code className="h-5 w-5 text-accent" />
                    </div>
                    <div>
                        <p className="text-body-sm text-text-muted">Specialization</p>
                        <p className="font-medium">{specializationLabel}</p>
                    </div>
                </Card>
                <Card className="flex items-start gap-3">
                    <div className="h-10 w-10 bg-accent/20 rounded-xl flex items-center justify-center shrink-0">
                        <TrendingUp className="h-5 w-5 text-accent" />
                    </div>
                    <div>
                        <p className="text-body-sm text-text-muted">Job Status</p>
                        <p className="font-medium">
                            {profile.looking_for_job ? (
                                <span className="text-success">Looking for opportunities</span>
                            ) : (
                                <span className="text-text-muted">Not actively looking</span>
                            )}
                        </p>
                    </div>
                </Card>
            </div>

            {/* Languages */}
            <Card>
                <h3 className="text-h4 mb-4">Primary Languages</h3>
                {profile.primary_languages && Object.keys(profile.primary_languages).length > 0 ? (
                    <LanguageBar languages={profile.primary_languages} maxBars={5} />
                ) : (
                    <p className="text-text-muted">No languages detected</p>
                )}
            </Card>

            {/* Contact Section */}
            <Card className="bg-accent/5 border-accent/20">
                <div className="flex flex-col md:flex-row items-center justify-between gap-4">
                    <div>
                        <h3 className="text-h4 mb-1">Interested in this developer?</h3>
                        <p className="text-text-secondary">
                            Reach out to discuss opportunities and learn more about their experience.
                        </p>
                    </div>
                    <Button size="lg" onClick={openContactModal}>
                        <Mail className="h-5 w-5" />
                        Contact Developer
                    </Button>
                </div>
            </Card>

            {/* Contact Modal */}
            <Modal
                open={contactOpen}
                onOpenChange={setContactOpen}
                title={`Contact ${profile.full_name || profile.github_username || 'Developer'}`}
                size="md"
            >
                {contactSent ? (
                    <div className="text-center py-8">
                        <div className="h-16 w-16 bg-success/10 rounded-full flex items-center justify-center mx-auto mb-4">
                            <CheckCircle className="h-8 w-8 text-success" />
                        </div>
                        <h3 className="text-h4 mb-2">Message Sent!</h3>
                        <p className="text-text-secondary">
                            Your message has been sent to the developer. They will receive it via email.
                        </p>
                    </div>
                ) : (
                    <div className="space-y-4">
                        <p className="text-text-secondary text-body-sm">
                            Send a message to {profile.full_name || profile.github_username} to express your interest.
                        </p>

                        {contactError && (
                            <div className="p-3 bg-danger/10 border border-danger/30 rounded-lg flex items-start gap-2">
                                <AlertCircle className="h-5 w-5 text-danger flex-shrink-0 mt-0.5" />
                                <span className="text-danger text-body-sm">{contactError}</span>
                            </div>
                        )}

                        <Input
                            label="Subject"
                            value={contactSubject}
                            onChange={(e) => setContactSubject(e.target.value)}
                            placeholder="e.g., Exciting opportunity at our company"
                        />
                        <div>
                            <label className="block text-body-sm font-medium mb-2">Message</label>
                            <textarea
                                className="w-full min-h-[150px] bg-background-surface border border-border rounded-lg px-4 py-3 text-text-primary placeholder:text-text-muted focus:outline-none focus:border-accent transition-colors"
                                value={contactBody}
                                onChange={(e) => setContactBody(e.target.value)}
                                placeholder="Write your message to the developer..."
                            />
                        </div>
                        <div className="flex justify-end gap-3 pt-2">
                            <Button variant="ghost" onClick={() => setContactOpen(false)}>
                                Cancel
                            </Button>
                            <Button onClick={handleContact} isLoading={isSending}>
                                <Send className="h-4 w-4" />
                                Send Message
                            </Button>
                        </div>
                    </div>
                )}
            </Modal>
        </div>
    )
}
