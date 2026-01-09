import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { ChevronLeft, ChevronRight, Check, Briefcase } from 'lucide-react'
import { Button, Card, Input, Textarea, Select, Badge } from '@/components/ui'
import { useCreateJob } from '@/hooks'
import { cn } from '@/utils'

const jobSchema = z.object({
    title: z.string().min(5, 'Title must be at least 5 characters'),
    description: z.string().min(100, 'Description must be at least 100 characters'),
    job_type: z.enum(['full_time', 'part_time', 'contract', 'internship']),
    experience_level: z.enum(['junior', 'mid', 'senior', 'lead']),
    years_experience: z.number().optional(),
    location: z.string().min(2, 'Location is required'),
    remote_option: z.enum(['remote', 'hybrid', 'onsite']),
    salary_min: z.number().optional(),
    salary_max: z.number().optional(),
    salary_currency: z.string().default('USD'),
    equity_offered: z.boolean().default(false),
    required_skills: z.array(z.string()).min(1, 'At least one skill is required'),
    nice_to_have_skills: z.array(z.string()).optional(),
    responsibilities: z.string().optional(),
    requirements: z.string().optional(),
    benefits: z.array(z.string()).optional(),
    application_url: z.string().url().optional().or(z.literal('')),
    application_email: z.string().email().optional().or(z.literal('')),
    use_internal_apply: z.boolean().default(false),
})

type JobForm = z.infer<typeof jobSchema>

const STEPS = ['Basic Info', 'Description', 'Skills', 'Compensation', 'Application', 'Review']

export default function PostJob() {
    const [step, setStep] = useState(0)
    const [skillInput, setSkillInput] = useState('')
    const [niceSkillInput, setNiceSkillInput] = useState('')
    const navigate = useNavigate()
    const { mutate: createJob, isPending } = useCreateJob()
    const [applyMethod, setApplyMethod] = useState<'internal' | 'url' | 'email'>('internal')

    const {
        register,
        handleSubmit,
        watch,
        setValue,
        trigger,
        formState: { errors },
    } = useForm<JobForm>({
        resolver: zodResolver(jobSchema),
        defaultValues: {
            job_type: 'full_time',
            experience_level: 'mid',
            remote_option: 'onsite',
            salary_currency: 'USD',
            equity_offered: false,
            required_skills: [],
            nice_to_have_skills: [],
            benefits: [],
            use_internal_apply: true,
        },
    })

    const formData = watch()

    const onSubmit = (data: JobForm) => {
        createJob(data, {
            onSuccess: (job) => {
                navigate(`/company/jobs/${job.id}/matches`)
            },
        })
    }

    const addSkill = (type: 'required' | 'nice') => {
        const input = type === 'required' ? skillInput : niceSkillInput
        const field = type === 'required' ? 'required_skills' : 'nice_to_have_skills'
        const currentSkills = formData[field] || []

        if (input && !currentSkills.includes(input)) {
            setValue(field, [...currentSkills, input])
        }

        if (type === 'required') {
            setSkillInput('')
        } else {
            setNiceSkillInput('')
        }
    }

    const removeSkill = (skill: string, type: 'required' | 'nice') => {
        const field = type === 'required' ? 'required_skills' : 'nice_to_have_skills'
        const currentSkills = formData[field] || []
        setValue(field, currentSkills.filter(s => s !== skill))
    }

    const validateStep = async (currentStep: number) => {
        let fieldsToValidate: (keyof JobForm)[] = []
        switch (currentStep) {
            case 0:
                fieldsToValidate = ['title', 'job_type', 'experience_level', 'location', 'remote_option']
                break
            case 1:
                fieldsToValidate = ['description']
                break
            case 2:
                fieldsToValidate = ['required_skills']
                break
            case 3:
                fieldsToValidate = ['salary_min', 'salary_max']
                break
            case 4:
                if (applyMethod === 'url') fieldsToValidate = ['application_url']
                if (applyMethod === 'email') fieldsToValidate = ['application_email']
                break
        }

        if (fieldsToValidate.length > 0) {
            return await trigger(fieldsToValidate)
        }
        return true
    }

    const nextStep = async () => {
        const isValid = await validateStep(step)
        if (isValid && step < STEPS.length - 1) setStep(step + 1)
    }

    const prevStep = () => {
        if (step > 0) setStep(step - 1)
    }

    return (
        <div className="max-w-3xl mx-auto">
            {/* Header */}
            <div className="mb-8">
                <h1 className="text-h2 mb-2">Post a New Job</h1>
                <p className="text-text-secondary">Find the perfect developer for your team</p>
            </div>

            {/* Progress Steps */}
            <div className="flex items-center justify-between mb-8">
                {STEPS.map((stepName, index) => (
                    <div key={stepName} className="flex items-center">
                        <button
                            type="button"
                            onClick={async () => {
                                // Only allow going back or to next step if current is valid
                                if (index < step) {
                                    setStep(index)
                                } else if (index === step + 1) {
                                    const isValid = await validateStep(step)
                                    if (isValid) setStep(index)
                                }
                            }}
                            className={cn(
                                'flex items-center justify-center h-10 w-10 rounded-full font-medium transition-colors',
                                index < step
                                    ? 'bg-success text-white'
                                    : index === step
                                        ? 'bg-accent text-white'
                                        : 'bg-background-surface-hover text-text-muted'
                            )}
                        >
                            {index < step ? <Check className="h-5 w-5" /> : index + 1}
                        </button>
                        {index < STEPS.length - 1 && (
                            <div className={cn(
                                'w-12 lg:w-24 h-1 mx-2',
                                index < step ? 'bg-success' : 'bg-background-surface-hover'
                            )} />
                        )}
                    </div>
                ))}
            </div>

            <form onSubmit={handleSubmit(onSubmit)}>
                <Card>
                    {/* Step 0: Basic Info */}
                    {step === 0 && (
                        <div className="space-y-6">
                            <h3 className="text-h4 mb-4">Basic Information</h3>
                            <Input
                                label="Job Title"
                                placeholder="e.g., Senior Frontend Developer"
                                {...register('title')}
                                error={errors.title?.message}
                            />
                            <div className="grid md:grid-cols-2 gap-4">
                                <Select
                                    label="Job Type"
                                    options={[
                                        { value: 'full_time', label: 'Full-time' },
                                        { value: 'part_time', label: 'Part-time' },
                                        { value: 'contract', label: 'Contract' },
                                        { value: 'internship', label: 'Internship' },
                                    ]}
                                    value={formData.job_type}
                                    onValueChange={(v) => setValue('job_type', v as JobForm['job_type'])}
                                />
                                <Select
                                    label="Experience Level"
                                    options={[
                                        { value: 'junior', label: 'Junior' },
                                        { value: 'mid', label: 'Mid-level' },
                                        { value: 'senior', label: 'Senior' },
                                        { value: 'lead', label: 'Lead' },
                                    ]}
                                    value={formData.experience_level}
                                    onValueChange={(v) => setValue('experience_level', v as JobForm['experience_level'])}
                                />
                            </div>
                            <div className="grid md:grid-cols-2 gap-4">
                                <Input
                                    label="Location"
                                    placeholder="e.g., San Francisco, CA"
                                    {...register('location')}
                                    error={errors.location?.message}
                                />
                                <Select
                                    label="Remote Option"
                                    options={[
                                        { value: 'remote', label: 'Fully Remote' },
                                        { value: 'hybrid', label: 'Hybrid' },
                                        { value: 'onsite', label: 'On-site' },
                                    ]}
                                    value={formData.remote_option}
                                    onValueChange={(v) => setValue('remote_option', v as JobForm['remote_option'])}
                                />
                            </div>
                        </div>
                    )}

                    {/* Step 1: Description */}
                    {step === 1 && (
                        <div className="space-y-6">
                            <h3 className="text-h4 mb-4">Job Description</h3>
                            <Textarea
                                label="Description"
                                placeholder="Describe the role, team, and what makes this opportunity exciting..."
                                className="min-h-[200px]"
                                {...register('description')}
                                error={errors.description?.message}
                            />
                            <Textarea
                                label="Responsibilities"
                                placeholder="What will this person be doing day-to-day?"
                                {...register('responsibilities')}
                            />
                            <Textarea
                                label="Requirements"
                                placeholder="What qualifications are needed?"
                                {...register('requirements')}
                            />
                        </div>
                    )}

                    {/* Step 2: Skills */}
                    {step === 2 && (
                        <div className="space-y-6">
                            <h3 className="text-h4 mb-4">Required Skills</h3>
                            <div>
                                <label className="block text-body-sm font-medium mb-2">
                                    Required Skills (at least 1)
                                </label>
                                <div className="flex gap-2 mb-2">
                                    <Input
                                        placeholder="Type a skill and press Add"
                                        value={skillInput}
                                        onChange={(e) => setSkillInput(e.target.value)}
                                        onKeyDown={(e) => {
                                            if (e.key === 'Enter') {
                                                e.preventDefault()
                                                addSkill('required')
                                            }
                                        }}
                                    />
                                    <Button type="button" onClick={() => addSkill('required')}>Add</Button>
                                </div>
                                <div className="flex flex-wrap gap-2">
                                    {formData.required_skills?.map((skill) => (
                                        <Badge key={skill} variant="primary" className="cursor-pointer" onClick={() => removeSkill(skill, 'required')}>
                                            {skill} ×
                                        </Badge>
                                    ))}
                                </div>
                                {errors.required_skills && (
                                    <p className="text-danger text-body-sm mt-1">{errors.required_skills.message}</p>
                                )}
                            </div>

                            <div>
                                <label className="block text-body-sm font-medium mb-2">
                                    Nice-to-Have Skills
                                </label>
                                <div className="flex gap-2 mb-2">
                                    <Input
                                        placeholder="Type a skill and press Add"
                                        value={niceSkillInput}
                                        onChange={(e) => setNiceSkillInput(e.target.value)}
                                        onKeyDown={(e) => {
                                            if (e.key === 'Enter') {
                                                e.preventDefault()
                                                addSkill('nice')
                                            }
                                        }}
                                    />
                                    <Button type="button" variant="secondary" onClick={() => addSkill('nice')}>Add</Button>
                                </div>
                                <div className="flex flex-wrap gap-2">
                                    {formData.nice_to_have_skills?.map((skill) => (
                                        <Badge key={skill} variant="default" className="cursor-pointer" onClick={() => removeSkill(skill, 'nice')}>
                                            {skill} ×
                                        </Badge>
                                    ))}
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Step 3: Compensation */}
                    {step === 3 && (
                        <div className="space-y-6">
                            <h3 className="text-h4 mb-4">Compensation & Benefits</h3>
                            <div className="grid md:grid-cols-3 gap-4">
                                <Input
                                    label="Min Salary"
                                    type="number"
                                    placeholder="80000"
                                    {...register('salary_min', { valueAsNumber: true })}
                                />
                                <Input
                                    label="Max Salary"
                                    type="number"
                                    placeholder="120000"
                                    {...register('salary_max', { valueAsNumber: true })}
                                />
                                <Select
                                    label="Currency"
                                    options={[
                                        { value: 'USD', label: 'USD' },
                                        { value: 'EUR', label: 'EUR' },
                                        { value: 'GBP', label: 'GBP' },
                                    ]}
                                    value={formData.salary_currency}
                                    onValueChange={(v) => setValue('salary_currency', v)}
                                />
                            </div>
                            <div className="flex items-center gap-3 p-4 bg-background-surface-hover rounded-xl">
                                <input
                                    type="checkbox"
                                    {...register('equity_offered')}
                                    className="h-5 w-5"
                                />
                                <div>
                                    <p className="font-medium">Equity Offered</p>
                                    <p className="text-body-sm text-text-muted">Does this role include equity compensation?</p>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Step 4: Application */}
                    {step === 4 && (
                        <div className="space-y-6">
                            <h3 className="text-h4 mb-4">Application Process</h3>
                            <div className="space-y-3">
                                {[
                                    { value: 'internal', label: 'Express Interest (Internal)', desc: 'Candidates show interest through RepoRecruit' },
                                    { value: 'url', label: 'External Application URL', desc: 'Redirect to your careers page' },
                                    { value: 'email', label: 'Email Application', desc: 'Receive applications via email' },
                                ].map((option) => (
                                    <label
                                        key={option.value}
                                        className={cn(
                                            'flex items-start gap-3 p-4 border rounded-xl cursor-pointer transition-colors',
                                            applyMethod === option.value
                                                ? 'border-accent bg-accent/5'
                                                : 'border-border hover:border-border-hover'
                                        )}
                                    >
                                        <input
                                            type="radio"
                                            name="applyMethod"
                                            checked={applyMethod === option.value}
                                            onChange={() => {
                                                const method = option.value as 'internal' | 'url' | 'email'
                                                setApplyMethod(method)
                                                setValue('use_internal_apply', method === 'internal')
                                                if (method !== 'url') setValue('application_url', '')
                                                if (method !== 'email') setValue('application_email', '')
                                            }}
                                            className="mt-1"
                                        />
                                        <div>
                                            <p className="font-medium">{option.label}</p>
                                            <p className="text-body-sm text-text-muted">{option.desc}</p>
                                        </div>
                                    </label>
                                ))}
                            </div>
                            {applyMethod === 'url' && (
                                <Input
                                    label="Application URL"
                                    placeholder="https://yourcompany.com/careers/..."
                                    {...register('application_url')}
                                    error={errors.application_url?.message}
                                />
                            )}
                            {applyMethod === 'email' && (
                                <Input
                                    label="Application Email"
                                    placeholder="careers@yourcompany.com"
                                    {...register('application_email')}
                                    error={errors.application_email?.message}
                                />
                            )}
                        </div>
                    )}

                    {/* Step 5: Review */}
                    {step === 5 && (
                        <div className="space-y-6">
                            <h3 className="text-h4 mb-4">Review Your Job</h3>
                            <div className="space-y-4">
                                <div className="p-4 bg-background-surface-hover rounded-xl">
                                    <p className="text-body-sm text-text-muted">Job Title</p>
                                    <p className="font-medium text-lg">{formData.title || 'Not set'}</p>
                                </div>
                                <div className="grid md:grid-cols-3 gap-4">
                                    <div className="p-4 bg-background-surface-hover rounded-xl">
                                        <p className="text-body-sm text-text-muted">Type</p>
                                        <p className="font-medium">{formData.job_type?.replace('_', ' ')}</p>
                                    </div>
                                    <div className="p-4 bg-background-surface-hover rounded-xl">
                                        <p className="text-body-sm text-text-muted">Level</p>
                                        <p className="font-medium">{formData.experience_level}</p>
                                    </div>
                                    <div className="p-4 bg-background-surface-hover rounded-xl">
                                        <p className="text-body-sm text-text-muted">Location</p>
                                        <p className="font-medium">{formData.location} ({formData.remote_option})</p>
                                    </div>
                                </div>
                                <div className="p-4 bg-background-surface-hover rounded-xl">
                                    <p className="text-body-sm text-text-muted mb-2">Required Skills</p>
                                    <div className="flex flex-wrap gap-2">
                                        {formData.required_skills?.map((skill) => (
                                            <Badge key={skill} variant="primary">{skill}</Badge>
                                        ))}
                                    </div>
                                </div>
                                {formData.salary_min || formData.salary_max ? (
                                    <div className="p-4 bg-background-surface-hover rounded-xl">
                                        <p className="text-body-sm text-text-muted">Salary Range</p>
                                        <p className="font-medium">
                                            {formData.salary_currency} {formData.salary_min?.toLocaleString()} - {formData.salary_max?.toLocaleString()}
                                        </p>
                                    </div>
                                ) : null}
                            </div>
                        </div>
                    )}

                    {/* Navigation */}
                    <div className="flex justify-between mt-8 pt-6 border-t border-border">
                        <Button
                            type="button"
                            variant="ghost"
                            onClick={prevStep}
                            disabled={step === 0}
                        >
                            <ChevronLeft className="h-4 w-4" />
                            Back
                        </Button>
                        {step < STEPS.length - 1 ? (
                            <Button type="button" onClick={nextStep}>
                                Next
                                <ChevronRight className="h-4 w-4" />
                            </Button>
                        ) : (
                            <Button type="submit" isLoading={isPending}>
                                <Briefcase className="h-4 w-4" />
                                Publish Job
                            </Button>
                        )}
                    </div>
                </Card>
            </form>
        </div>
    )
}
