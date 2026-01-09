import type { Config } from 'tailwindcss'

export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                // Deep Tech Theme
                background: {
                    DEFAULT: '#0A0E27',
                    surface: '#131937',
                    'surface-hover': '#1A2142',
                },
                accent: {
                    DEFAULT: '#6366F1',
                    hover: '#4F46E5',
                    light: '#818CF8',
                },
                success: '#10B981',
                warning: '#F59E0B',
                danger: '#EF4444',
                text: {
                    primary: '#F9FAFB',
                    secondary: '#9CA3AF',
                    muted: '#6B7280',
                },
                border: {
                    DEFAULT: 'rgba(255, 255, 255, 0.1)',
                    hover: 'rgba(99, 102, 241, 0.5)',
                },
            },
            fontFamily: {
                sans: ['Inter', 'system-ui', 'sans-serif'],
                mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
            },
            fontSize: {
                'display': ['3rem', { lineHeight: '3.5rem', fontWeight: '700' }],
                'h1': ['2.25rem', { lineHeight: '2.75rem', fontWeight: '700' }],
                'h2': ['1.875rem', { lineHeight: '2.375rem', fontWeight: '600' }],
                'h3': ['1.5rem', { lineHeight: '2rem', fontWeight: '600' }],
                'h4': ['1.25rem', { lineHeight: '1.75rem', fontWeight: '500' }],
                'body-lg': ['1.125rem', { lineHeight: '1.75rem' }],
                'body': ['1rem', { lineHeight: '1.5rem' }],
                'body-sm': ['0.875rem', { lineHeight: '1.25rem' }],
                'caption': ['0.75rem', { lineHeight: '1rem', fontWeight: '500' }],
            },
            borderRadius: {
                'xl': '12px',
                '2xl': '16px',
            },
            boxShadow: {
                'glow': '0 0 20px rgba(99, 102, 241, 0.15)',
                'glow-lg': '0 0 40px rgba(99, 102, 241, 0.25)',
            },
            animation: {
                'fade-in': 'fadeIn 0.2s ease-out',
                'slide-up': 'slideUp 0.3s ease-out',
                'scale-in': 'scaleIn 0.2s ease-out',
                'shimmer': 'shimmer 2s infinite linear',
            },
            keyframes: {
                fadeIn: {
                    '0%': { opacity: '0' },
                    '100%': { opacity: '1' },
                },
                slideUp: {
                    '0%': { opacity: '0', transform: 'translateY(10px)' },
                    '100%': { opacity: '1', transform: 'translateY(0)' },
                },
                scaleIn: {
                    '0%': { opacity: '0', transform: 'scale(0.95)' },
                    '100%': { opacity: '1', transform: 'scale(1)' },
                },
                shimmer: {
                    '0%': { backgroundPosition: '-200% 0' },
                    '100%': { backgroundPosition: '200% 0' },
                },
            },
        },
    },
    plugins: [],
} satisfies Config
