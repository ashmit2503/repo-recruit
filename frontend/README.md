# RepoRecruit Frontend

Modern React + TypeScript frontend for the RepoRecruit platform.

## Tech Stack

- **React 18** with TypeScript
- **Vite** - Build tool
- **React Router** - Routing
- **TanStack Query** - Data fetching
- **Zustand** - State management
- **Tailwind CSS** - Styling
- **Radix UI** - Accessible components
- **Framer Motion** - Animations
- **Recharts** - Data visualization

## Getting Started

### Install Dependencies

```bash
npm install
```

### Development Server

```bash
npm run dev
```

The app will be available at `http://localhost:3000`

### Build for Production

```bash
npm run build
```

### Preview Production Build

```bash
npm run preview
```

## Project Structure

```
src/
├── api/              # API client and endpoints
├── components/       # Reusable components
│   ├── charts/      # Chart components
│   ├── layout/      # Layout components
│   └── ui/          # Base UI components
├── hooks/           # Custom React hooks
├── pages/           # Page components
│   ├── developer/   # Developer pages
│   └── company/     # Company pages
├── stores/          # Zustand stores
├── styles/          # Global styles
├── types/           # TypeScript types
├── utils/           # Utility functions
├── App.tsx          # Main app component
└── main.tsx         # Entry point
```

## Environment Variables

Create a `.env` file in the root directory:

```env
VITE_API_URL=http://localhost:8000/api/v1
```

## Features

### For Developers
- GitHub integration for automatic code analysis
- Skill verification and proficiency scoring
- Job matching based on real code analysis
- Developer insights and analytics
- Repository management

### For Companies
- Post job listings
- AI-powered candidate matching
- Search developers by verified skills
- Direct developer communication
- Job analytics

## Design System

The app uses the "Deep Tech" theme with:
- Dark mode by default
- Accent color: Indigo (#6366F1)
- Glassmorphism effects
- Smooth animations
- Responsive design

## Contributing

1. Create a feature branch
2. Make your changes
3. Submit a pull request

## License

MIT
