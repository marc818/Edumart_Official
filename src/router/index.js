import AdminListingsView from '@/views/admin/AdminListingsView.vue'
import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

import ForgotPasswordView from '@/views/ForgotPasswordView.vue'
import ResetPasswordView from '@/views/ResetPasswordView.vue'

const routes = [
  {
    path: '/',
    name: 'root',
    redirect: { name: 'login' },
  },

  // PUBLIC AUTHENTICATION ROUTES
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
  },
  {
    path: '/forgot-password',
    name: 'forgot-password',
    component: ForgotPasswordView,
  },
  {
    path: '/reset-password',
    name: 'reset-password',
    component: ResetPasswordView,
  },

  // STUDENT ROUTES
  {
    path: '/student',
    component: () => import('@/views/student/StudentLayout.vue'),
    meta: { role: 'student' },
    redirect: { name: 'student-dashboard' },

    children: [
      {
        path: 'dashboard',
        name: 'student-dashboard',
        component: () => import('@/views/student/StudentDashboardView.vue'),
        meta: {
          title: 'Student Dashboard',
          subtitle: 'Your account status, cart, and marketplace activity.',
        },
      },
      {
        path: 'marketplace',
        name: 'student-marketplace',
        component: () => import('@/views/student/MarketplaceView.vue'),
        meta: {
          title: 'Marketplace',
          subtitle: 'Browse academic materials listed by CSU-Carig students.',
        },
      },
      {
        path: 'lockers',
        name: 'student-lockers',
        component: () => import('@/views/student/StudentLockersView.vue'),
        meta: {
          title: 'Pickup Lockers',
          subtitle: 'View available campus lockers and your assigned pickup space.',
        },
      },
      {
        path: 'profile',
        name: 'student-profile',
        component: () => import('@/views/student/ProfileView.vue'),
        meta: {
          title: 'My Profile',
          subtitle: 'Your registered EduMart account information.',
        },
      },
      {
        path: 'contact',
        name: 'student-contact',
        component: () => import('@/views/student/ContactView.vue'),
        meta: {
          title: 'Contact Us',
          subtitle: 'Have a question about EduMart? Send us a message.',
        },
      },
      {
        path: 'sell',
        name: 'student-sell',
        component: () => import('@/views/student/SellItemView.vue'),
        meta: {
          title: 'Sell an Item',
          subtitle: 'Upload product photos and submit an item for approval.'
        }
      },
    ],
  },

  // ADMIN ROUTES
  {
    path: '/admin',
    component: () => import('@/views/admin/AdminLayout.vue'),
    meta: { role: 'admin' },
    redirect: { name: 'admin-dashboard' },

    children: [
      {
        path: 'dashboard',
        name: 'admin-dashboard',
        component: () => import('@/views/admin/AdminDashboardView.vue'),
        meta: {
          title: 'Admin Dashboard',
          subtitle: 'Student authenticity, seller verification, and marketplace safety.',
        },
      },
      {
        path: 'students',
        name: 'admin-students',
        component: () => import('@/views/admin/StudentVerificationView.vue'),
        meta: {
          title: 'Student Verification',
          subtitle: 'Review and validate CSU student registration requests.',
        },
      },
      {
        path: 'listings',
        name: 'admin-listings',
        component: () => import('@/views/admin/PlaceholderView.vue'),
        props: {
          heading: 'Item / Seller Verification',
          text: 'Only verified students may submit listings. Approved listings are visible in the marketplace.',
        },
        meta: {
          title: 'Item Verification',
          subtitle: 'Review seller listings before they appear in EduMart.',
        },
      },
      {
        path: 'lockers',
        name: 'admin-lockers',
        component: () => import('@/views/admin/AdminLockersView.vue'),
        meta: {
          title: 'Locker Availability',
          subtitle: 'Monitor locker availability, occupancy, and assignments in real time.',
        },
      },
      {
        path: 'audit',
        name: 'admin-audit',
        component: () => import('@/views/admin/PlaceholderView.vue'),
        props: {
          heading: 'Verification Audit Trail',
          text: 'Every administrator verification action is recorded in the database.',
        },
        meta: {
          title: 'Verification Audit Trail',
          subtitle: 'A permanent record of administrator verification actions.',
        },
      },
      {
        path: 'settings',
        name: 'admin-settings',
        component: () => import('@/views/admin/PlaceholderView.vue'),
        props: {
          heading: 'Administrator Settings',
          text: 'Role-based access control, document protection, and verification permissions.',
        },
        meta: {
          title: 'Administrator Settings',
          subtitle: 'Manage administrative access and verification permissions.',
        },
      },
      {
        path: 'listings',
        name: 'admin-listings',
        component: AdminListingsView,
        meta: {
          title: 'Item Verification',
          subtitle: 'Review seller listings before they appear in EduMart.'
        }
      },

    ],
  },

  // 404 FALLBACK
  {
    path: '/:pathMatch(.*)*',
    redirect: { name: 'root' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// SESSION-BASED NAVIGATION GUARD
router.beforeEach(async (to) => {
  const auth = useAuthStore()

  const publicRoutes = [
    'login',
    'forgot-password',
    'reset-password',
  ]

  if (publicRoutes.includes(to.name)) {
    if (to.name === 'login' && !auth.sessionChecked) {
      await auth.checkSession()
    }

    if (to.name === 'login' && auth.isLoggedIn) {
      return auth.homePath
    }

    return true
  }

  const authenticated = await auth.checkSession()

  if (!authenticated) {
    return { name: 'login' }
  }

  if (to.name === 'root') {
    return auth.homePath
  }

  const requiredRole = to.matched.find(
    (record) => record.meta.role,
  )?.meta.role

  if (requiredRole && auth.role !== requiredRole) {
    return auth.homePath
  }

  return true
})

export default router
