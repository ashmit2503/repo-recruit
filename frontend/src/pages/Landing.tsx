import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
    Github, Code2, Sparkles, Target, Shield, TrendingUp,
    ArrowRight, CheckCircle, Users, Building
} from 'lucide-react'
import { Button } from '@/components/ui'

export default function Landing() {

    const fadeInUp = {
        initial: { opacity: 0, y: 20 },
        animate: { opacity: 1, y: 0 },
        transition: { duration: 0.5 },
    }

    const stagger = {
        animate: {
            transition: {
                staggerChildren: 0.1,
            },
        },
    }

    return (
        <div className="min-h-screen bg-background">

            {/* Hero Section */}
            <section className="relative overflow-hidden pt-20 pb-32">
                <div className="absolute inset-0 bg-gradient-to-b from-accent/5 to-transparent" />
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative">
                    <motion.div
                        className="text-center max-w-4xl mx-auto"
                        initial="initial"
                        animate="animate"
                        variants={stagger}
                    >
                        <motion.h1
                            className="text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight mb-6"
                            variants={fadeInUp}
                        >
                            Get Hired for Your{' '}
                            <span className="text-gradient">Code</span>,{' '}
                            Not Your Resume
                        </motion.h1>
                        <motion.p
                            className="text-xl text-text-secondary mb-10 max-w-2xl mx-auto"
                            variants={fadeInUp}
                        >
                            RepoRecruit analyzes your GitHub repositories to match you with companies
                            seeking your proven skills. Let your code speak for itself.
                        </motion.p>
                        <motion.div
                            className="flex flex-col sm:flex-row items-center justify-center gap-4"
                            variants={fadeInUp}
                        >
                            <Link to="/register">
                                <Button size="lg" className="gap-2">
                                    <Github className="h-5 w-5" />
                                    Connect GitHub
                                </Button>
                            </Link>
                            <button
                                onClick={() => {
                                    document.getElementById('how-it-works')?.scrollIntoView({
                                        behavior: 'smooth',
                                        block: 'start'
                                    })
                                }}
                            >
                                <Button variant="ghost" size="lg">
                                    How It Works
                                    <ArrowRight className="h-5 w-5 ml-2" />
                                </Button>
                            </button>
                        </motion.div>
                    </motion.div>

                    {/* Stats */}
                    <motion.div
                        className="mt-20 grid grid-cols-3 gap-8 max-w-2xl mx-auto"
                        initial={{ opacity: 0, y: 40 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.5, duration: 0.6 }}
                    >
                        <div className="text-center">
                            <div className="text-3xl font-bold text-accent">10K+</div>
                            <div className="text-text-muted text-sm">Developers</div>
                        </div>
                        <div className="text-center">
                            <div className="text-3xl font-bold text-accent">500+</div>
                            <div className="text-text-muted text-sm">Companies</div>
                        </div>
                        <div className="text-center">
                            <div className="text-3xl font-bold text-accent">85%</div>
                            <div className="text-text-muted text-sm">Match Rate</div>
                        </div>
                    </motion.div>
                </div>
            </section>

            {/* How It Works */}
            <section id="how-it-works" className="py-24 bg-background-surface">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div className="text-center mb-16">
                        <h2 className="text-h1 mb-4">How It Works</h2>
                        <p className="text-text-secondary text-lg max-w-2xl mx-auto">
                            Three simple steps to find your perfect match
                        </p>
                    </div>
                    <div className="grid md:grid-cols-3 gap-8">
                        {[
                            {
                                icon: Github,
                                title: 'Connect GitHub',
                                description: 'OAuth in 10 seconds. We analyze your public repositories to understand your skills.',
                            },
                            {
                                icon: Sparkles,
                                title: 'Get Analyzed',
                                description: 'Our AI evaluates code quality, extracts skills, and scores your work objectively.',
                            },
                            {
                                icon: Target,
                                title: 'Match with Jobs',
                                description: 'Companies see your actual skills. Get matched based on proven ability, not keywords.',
                            },
                        ].map((step, index) => (
                            <motion.div
                                key={step.title}
                                className="relative bg-background border border-border rounded-xl p-8 text-center"
                                initial={{ opacity: 0, y: 20 }}
                                whileInView={{ opacity: 1, y: 0 }}
                                viewport={{ once: true }}
                                transition={{ delay: index * 0.2 }}
                            >
                                <div className="h-16 w-16 bg-accent/10 rounded-2xl flex items-center justify-center mx-auto mb-6">
                                    <step.icon className="h-8 w-8 text-accent" />
                                </div>
                                <h3 className="text-h4 mb-3">{step.title}</h3>
                                <p className="text-text-secondary">{step.description}</p>
                                <div className="absolute -top-4 -left-4 h-8 w-8 bg-accent rounded-full flex items-center justify-center text-white font-bold">
                                    {index + 1}
                                </div>
                            </motion.div>
                        ))}
                    </div>
                </div>
            </section>

            {/* Features Grid */}
            <section className="py-24">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div className="text-center mb-16">
                        <h2 className="text-h1 mb-4">Why RepoRecruit?</h2>
                        <p className="text-text-secondary text-lg">
                            A better way to connect developers and companies
                        </p>
                    </div>
                    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
                        {[
                            {
                                icon: Code2,
                                title: 'Real Code Analysis',
                                description: 'We look at actual code, not resume keywords. Your repositories tell the real story.',
                            },
                            {
                                icon: CheckCircle,
                                title: 'Verified Skills',
                                description: 'Skills extracted and verified from your actual codebase. No more lying about experience.',
                            },
                            {
                                icon: TrendingUp,
                                title: 'Quality Scoring',
                                description: 'Objective metrics based on documentation, testing, and code patterns.',
                            },
                            {
                                icon: Target,
                                title: 'Smart Matching',
                                description: 'AI-powered compatibility scoring that considers skills, experience, and projects.',
                            },
                            {
                                icon: Sparkles,
                                title: 'Career Insights',
                                description: 'Personalized recommendations to improve your profile and land better opportunities.',
                            },
                            {
                                icon: Shield,
                                title: 'Private & Secure',
                                description: 'Your data stays safe. Control what companies can see about your profile.',
                            },
                        ].map((feature, index) => (
                            <motion.div
                                key={feature.title}
                                className="bg-background-surface border border-border rounded-xl p-6 hover:border-border-hover hover:shadow-glow transition-all"
                                initial={{ opacity: 0, y: 20 }}
                                whileInView={{ opacity: 1, y: 0 }}
                                viewport={{ once: true }}
                                transition={{ delay: index * 0.1 }}
                            >
                                <div className="h-12 w-12 bg-accent/10 rounded-xl flex items-center justify-center mb-4">
                                    <feature.icon className="h-6 w-6 text-accent" />
                                </div>
                                <h3 className="text-h4 mb-2">{feature.title}</h3>
                                <p className="text-text-secondary text-body-sm">{feature.description}</p>
                            </motion.div>
                        ))}
                    </div>
                </div>
            </section>

            {/* For Developers / For Companies */}
            <section className="py-24 bg-background-surface">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div className="grid lg:grid-cols-2 gap-12">
                        {/* For Developers */}
                        <div className="bg-background border border-border rounded-2xl p-8">
                            <div className="flex items-center gap-3 mb-6">
                                <div className="h-12 w-12 bg-accent/10 rounded-xl flex items-center justify-center">
                                    <Users className="h-6 w-6 text-accent" />
                                </div>
                                <h3 className="text-h3">For Developers</h3>
                            </div>
                            <ul className="space-y-4 mb-8">
                                {[
                                    'Get discovered based on verifiable skills',
                                    'See how you compare to other developers',
                                    'Receive personalized improvement tips',
                                    'Match with jobs that fit your real experience',
                                ].map((item) => (
                                    <li key={item} className="flex items-start gap-3">
                                        <CheckCircle className="h-5 w-5 text-success shrink-0 mt-0.5" />
                                        <span className="text-text-secondary">{item}</span>
                                    </li>
                                ))}
                            </ul>
                            <Link to="/register">
                                <Button className="w-full">
                                    <Github className="h-5 w-5 mr-2" />
                                    Get Started as Developer
                                </Button>
                            </Link>
                        </div>

                        {/* For Companies */}
                        <div className="bg-background border border-border rounded-2xl p-8">
                            <div className="flex items-center gap-3 mb-6">
                                <div className="h-12 w-12 bg-accent/10 rounded-xl flex items-center justify-center">
                                    <Building className="h-6 w-6 text-accent" />
                                </div>
                                <h3 className="text-h3">For Companies</h3>
                            </div>
                            <ul className="space-y-4 mb-8">
                                {[
                                    'Find developers with proven, verified skills',
                                    'Skip resume screening—see actual code quality',
                                    'Get AI-powered candidate recommendations',
                                    'Reduce time-to-hire with better matches',
                                ].map((item) => (
                                    <li key={item} className="flex items-start gap-3">
                                        <CheckCircle className="h-5 w-5 text-success shrink-0 mt-0.5" />
                                        <span className="text-text-secondary">{item}</span>
                                    </li>
                                ))}
                            </ul>
                            <Link to="/register">
                                <Button variant="secondary" className="w-full">
                                    Start Hiring
                                </Button>
                            </Link>
                        </div>
                    </div>
                </div>
            </section>

            {/* Final CTA */}
            <section className="py-24">
                <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
                    <h2 className="text-h1 mb-4">Ready to Get Started?</h2>
                    <p className="text-text-secondary text-lg mb-8">
                        Join thousands of developers who are getting hired for their actual skills.
                    </p>
                    <Link to="/register">
                        <Button size="lg">
                            <Github className="h-5 w-5 mr-2" />
                            Connect GitHub Now
                        </Button>
                    </Link>
                </div>
            </section>

            {/* Footer */}
            <footer className="border-t border-border py-12">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div className="flex flex-col md:flex-row items-center justify-between gap-4">
                        <div className="flex items-center gap-2">
                            <div className="h-6 w-6 bg-accent rounded flex items-center justify-center">
                                <Github className="h-4 w-4 text-white" />
                            </div>
                            <span className="font-semibold">RepoRecruit</span>
                        </div>
                        <div className="flex items-center gap-6 text-body-sm text-text-muted">
                            <span className="cursor-default">About</span>
                            <span className="cursor-default">Privacy</span>
                            <span className="cursor-default">Terms</span>
                            <span className="cursor-default">Contact</span>
                        </div>
                        <p className="text-body-sm text-text-muted">
                            © 2024 RepoRecruit. All rights reserved.
                        </p>
                    </div>
                </div>
            </footer>
        </div>
    )
}
