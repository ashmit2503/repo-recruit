import React from 'react'
import ReactDOM from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import { ToastContainer } from './components/ui'
import './styles/index.css'

const queryClient = new QueryClient({
    defaultOptions: {
        queries: {
            staleTime: 5 * 60 * 1000, // 5 minutes
            retry: (failureCount, error) => {
                // Don't retry on 4xx errors (client errors)
                const status = (error as { response?: { status?: number } })?.response?.status
                if (status && status >= 400 && status < 500) {
                    return false
                }
                // Retry once on 5xx errors
                if (status && status >= 500) {
                    return failureCount < 1
                }
                return failureCount < 1
            },
            refetchOnWindowFocus: false,
        },
        mutations: {
            retry: false, // Don't retry mutations
        },
    },
})

ReactDOM.createRoot(document.getElementById('root')!).render(
    <React.StrictMode>
        <QueryClientProvider client={queryClient}>
            <BrowserRouter>
                <App />
                <ToastContainer />
            </BrowserRouter>
        </QueryClientProvider>
    </React.StrictMode>,
)
