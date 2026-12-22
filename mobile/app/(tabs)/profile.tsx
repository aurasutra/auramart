import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Alert,
  Linking,
} from 'react-native';
import { Image } from 'expo-image';
import { useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useAuth, useUser } from '@clerk/expo';
import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useUserStore } from '../../store/userStore';
import { useCartStore } from '../../store/cartStore';
import { useWishlistStore } from '../../store/wishlistStore';
import api from '../../services/api';
import { colors, fonts, fontSize, spacing, radius, shadows } from '../../theme';

function ProfileMenuItem({
  icon,
  label,
  subtitle,
  onPress,
  color,
}: {
  icon: string;
  label: string;
  subtitle?: string;
  onPress: () => void;
  color?: string;
}) {
  return (
    <TouchableOpacity style={styles.menuItem} onPress={onPress} activeOpacity={0.8}>
      <View style={[styles.menuIcon, { backgroundColor: color ? `${color}15` : colors.primarySoft }]}>
        <MaterialCommunityIcons name={icon as any} size={22} color={color || colors.primary} />
      </View>
      <View style={styles.menuContent}>
        <Text style={[styles.menuLabel, color ? { color } : null]}>{label}</Text>
        {subtitle && <Text style={styles.menuSubtitle}>{subtitle}</Text>}
      </View>
      <MaterialCommunityIcons name="chevron-right" size={20} color={colors.textTertiary} />
    </TouchableOpacity>
  );
}

export default function ProfileScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { signOut } = useAuth();
  const { user } = useUser();
  const profile = useUserStore((s) => s.profile);
  const wishlistCount = useWishlistStore((s) => s.productIds.length);
  const clearUser = useUserStore((s) => s.clearUser);
  const clearCart = useCartStore((s) => s.clearLocal);
  const clearWishlist = useWishlistStore((s) => s.clearLocal);

  const handleSignOut = () => {
    Alert.alert('Sign Out', 'Are you sure you want to sign out?', [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Sign Out',
        style: 'destructive',
        onPress: async () => {
          clearUser();
          clearCart();
          clearWishlist();
          await signOut();
        },
      },
    ]);
  };

  const handleDeleteAccount = () => {
    Alert.alert(
      'Delete Account',
      'This will permanently delete your AuraMart login, cart, wishlist, and saved addresses. Order history is retained in de-identified form where required by law. Continue?',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Delete Account',
          style: 'destructive',
          onPress: async () => {
            try {
              await api.delete('/api/users/account');
              clearUser();
              clearCart();
              clearWishlist();
              await signOut();
            } catch {
              Alert.alert(
                'Deletion Failed',
                'Could not delete your account right now. Please try again or email support@aurasutra.org.'
              );
            }
          },
        },
      ]
    );
  };

  const displayName = profile?.name || user?.fullName || user?.firstName || 'User';
  const avatarUrl = profile?.avatar_url || user?.imageUrl;

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={[
        styles.scrollContent,
        { paddingTop: insets.top > 0 ? Math.max(0, insets.top - 4) : spacing.sm },
      ]}
      showsVerticalScrollIndicator={false}
    >
      {/* Profile Header */}
      <View style={styles.profileHeaderCard}>
        {avatarUrl ? (
          <Image source={{ uri: avatarUrl }} style={styles.avatar} contentFit="cover" transition={200} />
        ) : (
          <View style={[styles.avatar, styles.avatarPlaceholder]}>
            <MaterialCommunityIcons name="account" size={36} color={colors.primary} />
          </View>
        )}
        <View style={styles.headerTextGroup}>
          <Text style={styles.greetingTitle}>Hello, {displayName} 👋</Text>
          <Text style={styles.welcomeSubtext}>Welcome back!</Text>
        </View>
      </View>

      {/* Main Account Options List */}
      <View style={styles.menuCard}>
        <ProfileMenuItem
          icon="package-variant-closed"
          label="My Orders"
          subtitle="Track, return or buy again"
          onPress={() => router.push('/(tabs)/orders')}
        />
        <View style={styles.menuDivider} />

        <ProfileMenuItem
          icon="heart-outline"
          label="Wishlist"
          subtitle={`Saved items (${wishlistCount})`}
          onPress={() => router.push('/wishlist')}
        />
        <View style={styles.menuDivider} />

        <ProfileMenuItem
          icon="map-marker-outline"
          label="My Addresses"
          subtitle="Manage delivery address"
          onPress={() => router.push('/addresses')}
        />
        <View style={styles.menuDivider} />

        <ProfileMenuItem
          icon="account-cog-outline"
          label="Profile Settings"
          subtitle="Name, phone, avatar"
          onPress={() => router.push('/profile/edit')}
        />
        <View style={styles.menuDivider} />

        <ProfileMenuItem
          icon="star-outline"
          label="Reviews"
          subtitle="Your product reviews"
          onPress={() => router.push('/profile/reviews' as any)}
        />
        <View style={styles.menuDivider} />

        <ProfileMenuItem
          icon="credit-card-outline"
          label="Payment History"
          subtitle="View transactions"
          onPress={() => router.push('/profile/payments' as any)}
        />
        <View style={styles.menuDivider} />

        <ProfileMenuItem
          icon="help-circle-outline"
          label="Help & Support"
          subtitle="Get assistance"
          onPress={() => Alert.alert('Support', 'Contact us at support@aurasutra.org')}
        />
        <View style={styles.menuDivider} />

        <ProfileMenuItem
          icon="shield-lock-outline"
          label="Privacy Policy"
          subtitle="How we handle your data"
          onPress={() => Linking.openURL('https://www.aurasutra.org/privacy-policy')}
        />
        <View style={styles.menuDivider} />

        <ProfileMenuItem
          icon="account-remove-outline"
          label="Account Deletion Info"
          subtitle="Web deletion request & retention details"
          onPress={() => Linking.openURL('https://www.aurasutra.org/delete-account')}
        />
      </View>

      {/* Sign Out & Delete Account Card */}
      <View style={[styles.menuCard, { marginTop: spacing.lg }]}>
        <ProfileMenuItem
          icon="logout"
          label="Sign Out"
          onPress={handleSignOut}
          color={colors.error}
        />
        <View style={styles.menuDivider} />
        <ProfileMenuItem
          icon="delete-forever-outline"
          label="Delete Account"
          subtitle="Permanently delete your account"
          onPress={handleDeleteAccount}
          color={colors.error}
        />
      </View>

      {/* #goHealth Community Banner */}
      <View style={styles.communityBannerContainer}>
        <Image
          source={require('../../assets/#goHealth_ Connected Care in Bhilai.png')}
          style={styles.communityBannerImage}
          contentFit="contain"
          transition={200}
        />
      </View>

      {/* App info */}
      <Text style={styles.versionText}>AuraMart v1.0.0</Text>
      <TouchableOpacity
        onPress={() => Linking.openURL('https://www.aurasutra.org')}
        accessibilityLabel="Open AuraSutra website"
      >
        <Text style={[styles.versionSubtext, styles.versionLink]}>Part of the AuraSutra ecosystem</Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  scrollContent: { paddingHorizontal: spacing.md, paddingTop: spacing.md, paddingBottom: 80 },
  profileHeaderCard: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: spacing.xl,
    backgroundColor: colors.surface,
    borderRadius: 24,
    marginBottom: spacing.lg,
    ...shadows.sm,
  },
  avatar: {
    width: 60,
    height: 60,
    borderRadius: 30,
    marginRight: spacing.lg,
  },
  avatarPlaceholder: {
    backgroundColor: colors.primarySoft,
    justifyContent: 'center',
    alignItems: 'center',
  },
  headerTextGroup: {
    flex: 1,
  },
  greetingTitle: {
    fontFamily: fonts.headingBold,
    fontSize: 20,
    color: colors.textPrimary,
  },
  welcomeSubtext: {
    fontFamily: fonts.body,
    fontSize: fontSize.xs,
    color: colors.textSecondary,
    marginTop: 2,
  },
  menuCard: {
    backgroundColor: colors.surface,
    borderRadius: 24,
    overflow: 'hidden',
    ...shadows.sm,
  },
  menuItem: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.md,
  },
  menuIcon: {
    width: 38,
    height: 38,
    borderRadius: radius.md,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: spacing.md,
  },
  menuContent: {
    flex: 1,
  },
  menuLabel: {
    fontFamily: fonts.bodySemiBold,
    fontSize: fontSize.md,
    color: colors.textPrimary,
  },
  menuSubtitle: {
    fontFamily: fonts.body,
    fontSize: fontSize.xs,
    color: colors.textSecondary,
    marginTop: 1,
  },
  menuDivider: {
    height: 1,
    backgroundColor: colors.divider,
    marginLeft: spacing.lg + 38 + spacing.md,
  },
  versionText: {
    fontFamily: fonts.bodyMedium,
    fontSize: fontSize.xs,
    color: colors.textTertiary,
    textAlign: 'center',
    marginTop: spacing['2xl'],
  },
  versionSubtext: {
    fontFamily: fonts.body,
    fontSize: fontSize.xs,
    color: colors.textTertiary,
    textAlign: 'center',
    marginTop: 2,
  },
  versionLink: {
    color: colors.primary,
    textDecorationLine: 'underline',
  },
  communityBannerContainer: {
    width: '100%',
    marginTop: spacing.xl,
    marginBottom: spacing.xs,
    alignItems: 'center',
    justifyContent: 'center',
  },
  communityBannerImage: {
    width: '100%',
    aspectRatio: 1,
    borderRadius: radius.lg,
  },
});
