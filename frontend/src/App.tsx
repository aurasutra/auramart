import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";
import { Suspense, lazy, useEffect, useLayoutEffect, useRef } from "react";
import { ClerkProvider, useAuth, useUser } from "@clerk/clerk-react";
import { registerTokenGetter } from "./lib/api";
import { Home } from "./pages/Home";
import { Login } from "./pages/Login";
import { useUserStore } from "./store/userStore";
import { useCartStore } from "./store/cartStore";
import { useWishlistStore } from "./store/wishlistStore";
import { Loader2 } from "lucide-react";

const ProductDetail = lazy(() => import("./pages/ProductDetail"));
const Cart = lazy(() => import("./pages/Cart").then((m) => ({ default: m.Cart })));
const Checkout = lazy(() => import("./pages/Checkout").then((m) => ({ default: m.Checkout })));
const Orders = lazy(() => import("./pages/Orders").then((m) => ({ default: m.Orders })));
const Admin = lazy(() => import("./pages/Admin").then((m) => ({ default: m.Admin })));
const OrderSuccess = lazy(() => import("./pages/OrderSuccess").then((m) => ({ default: m.OrderSuccess })));
const Wishlist = lazy(() => import("./pages/Wishlist").then((m) => ({ default: m.Wishlist })));
const PrivacyPolicy = lazy(() => import("./pages/PrivacyPolicy"));
const DeleteAccount = lazy(() => import("./pages/DeleteAccount"));

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isSignedIn, isLoaded } = useUser();
  if (!isLoaded) return null;
  return isSignedIn ? <>{children}</> : <Navigate to="/login" />;
}

function AdminRoute({ children }: { children: React.ReactNode }) {
  const { isLoaded: clerkLoaded, isSignedIn } = useUser();
  const { profile, loading: profileLoading } = useUserStore();
  
  if (!clerkLoaded || (isSignedIn && profileLoading && !profile)) {
    return (
      <div style={{ minHeight: "100vh", display: "grid", placeItems: "center", background: "var(--bg)" }}>
        <Loader2 className="animate-spin" style={{ color: "var(--accent)" }} />
      </div>
    );
  }

  const isAdmin = profile?.role === "admin";
  return isSignedIn && isAdmin ? <>{children}</> : <Navigate to="/" />;
}





function AppRoutes() {
  const { getToken } = useAuth();
  const { user, isSignedIn, isLoaded } = useUser();
  const syncProfile = useUserStore((state) => state.syncProfile);
  const fetchAddress = useUserStore((state) => state.fetchAddress);
  const fetchCart = useCartStore((state) => state.fetchCart);
  const fetchWishlist = useWishlistStore((state) => state.fetchWishlist);
  const lastSyncedId = useRef<string | null>(null);

  useLayoutEffect(() => {
    registerTokenGetter(() => getToken());
    return () => registerTokenGetter(null);
  }, [getToken]);

  useEffect(() => {
    if (isLoaded && isSignedIn && user && lastSyncedId.current !== user.id) {
      lastSyncedId.current = user.id;
      syncProfile({
        id: user.id,
        email: user.primaryEmailAddress?.emailAddress,
        name: user.fullName || user.firstName || user.username || "Verified User",
        avatar_url: user.imageUrl,
        phone: user.primaryPhoneNumber?.phoneNumber
      }).then(() => {
        fetchCart(user.id);
        fetchWishlist(user.id);
        fetchAddress(user.id);
      }).catch(err => {
        console.error("SYNC: Failed", err);
        lastSyncedId.current = null;
      });
    }
  }, [isLoaded, isSignedIn, user, syncProfile, fetchCart, fetchWishlist, fetchAddress]);

  return (
    <div className="app-shell">
      <div className="night-light-filter" />
      <div className="shell-glow" />
      <Suspense fallback={<div className="min-h-screen flex items-center justify-center"><Loader2 className="animate-spin w-8 h-8 text-emerald-600" /></div>}>
        <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/product/:id" element={<ProductDetail />} />
        <Route path="/login" element={<Login />} />
        <Route
          path="/cart"
          element={
            <ProtectedRoute>
              <Cart />
            </ProtectedRoute>
          }
        />
        <Route
          path="/checkout"
          element={
            <ProtectedRoute>
              <Checkout />
            </ProtectedRoute>
          }
        />
        <Route
          path="/orders"
          element={
            <ProtectedRoute>
              <Orders />
            </ProtectedRoute>
          }
        />
        <Route
          path="/wishlist"
          element={
            <ProtectedRoute>
              <Wishlist />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin"
          element={
            <AdminRoute>
              <Admin />
            </AdminRoute>
          }
        />
        <Route
          path="/order-success/:id"
          element={
            <ProtectedRoute>
              <OrderSuccess />
            </ProtectedRoute>
          }
        />
        <Route path="/privacy-policy" element={<PrivacyPolicy />} />
        <Route path="/delete-account" element={<DeleteAccount />} />
      </Routes>
      </Suspense>
    </div>
  );
}

export default function App() {
  const publishableKey = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY;
  
  return (
    <ClerkProvider publishableKey={publishableKey}>
      <Router>
        <AppRoutes />
      </Router>
    </ClerkProvider>
  );
}
