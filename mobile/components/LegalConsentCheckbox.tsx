import React from 'react';
import { Linking, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { MaterialCommunityIcons } from '@expo/vector-icons';
import { colors, fonts, fontSize, spacing } from '../theme';

const TERMS_URL = 'https://www.aurasutra.org/terms-and-conditions';
const PRIVACY_URL = 'https://www.aurasutra.org/privacy-policy';

type LegalConsentCheckboxProps = {
  checked: boolean;
  onToggle: () => void;
  error?: boolean;
};

export function LegalConsentCheckbox({ checked, onToggle, error }: LegalConsentCheckboxProps) {
  return (
    <View style={styles.row}>
      <TouchableOpacity
        onPress={onToggle}
        activeOpacity={0.75}
        style={styles.checkboxTouch}
        accessibilityRole="checkbox"
        accessibilityState={{ checked }}
        accessibilityLabel="Consent to DPDP Act 2023, essential storage, Terms and Privacy Policy"
      >
        <View
          style={[
            styles.checkbox,
            checked && styles.checkboxChecked,
            !checked && error && styles.checkboxError,
          ]}
        >
          {checked ? (
            <MaterialCommunityIcons name="check" size={14} color={colors.textInverse} />
          ) : null}
        </View>
      </TouchableOpacity>
      <Text style={styles.text}>
        I consent under the DPDP Act, 2023 to process my order &amp; account data, accept strictly necessary session storage/cookies, and agree to the{' '}
        <Text style={styles.link} onPress={() => void Linking.openURL(TERMS_URL).catch(() => {})}>
          Terms &amp; Conditions
        </Text>{' '}
        and{' '}
        <Text style={styles.link} onPress={() => void Linking.openURL(PRIVACY_URL).catch(() => {})}>
          Privacy Policy
        </Text>
        . I acknowledge AuraMart is a Section 79 IT Act intermediary and transactions are between independent vendors and buyers.
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: spacing.sm,
    marginBottom: spacing.md,
  },
  checkboxTouch: {
    paddingTop: 2,
  },
  checkbox: {
    width: 20,
    height: 20,
    borderRadius: 5,
    borderWidth: 1.5,
    borderColor: colors.border,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
  },
  checkboxChecked: {
    backgroundColor: colors.primary,
    borderColor: colors.primary,
  },
  checkboxError: {
    borderColor: colors.error,
  },
  text: {
    flex: 1,
    fontFamily: fonts.body,
    fontSize: fontSize.xs,
    color: colors.textSecondary,
    lineHeight: 18,
  },
  link: {
    color: colors.primary,
    fontFamily: fonts.bodyBold,
    textDecorationLine: 'underline',
  },
});
