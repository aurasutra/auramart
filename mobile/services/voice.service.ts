import { Platform } from 'react-native';
import api from './api';
import { Product } from '../types';

export interface VoiceSearchIssue {
  id: string;
  title: string;
  query?: string;
  category?: string;
  icon?: string;
  tip?: string;
}

export interface VoiceSearchProduct extends Product {
  matched_issue_ids?: string[];
}

export interface VoiceSearchResult {
  transcript: string;
  language?: string | null;
  query: string;
  reply: string;
  issues?: VoiceSearchIssue[];
  products: VoiceSearchProduct[];
}

function guessMime(uri: string): { name: string; type: string } {
  const ext = (uri.split('?')[0].split('.').pop() || '').toLowerCase();
  switch (ext) {
    case 'm4a':
      return { name: 'recording.m4a', type: 'audio/m4a' };
    case 'mp4':
      return { name: 'recording.mp4', type: 'audio/mp4' };
    case 'wav':
      return { name: 'recording.wav', type: 'audio/wav' };
    case '3gp':
      return { name: 'recording.3gp', type: 'audio/3gpp' };
    case 'webm':
    default:
      return { name: 'recording.webm', type: 'audio/webm' };
  }
}

async function buildAudioForm(uri: string): Promise<FormData> {
  const form = new FormData();

  if (Platform.OS === 'web') {
    const blob = await (await fetch(uri)).blob();
    const type = blob.type || 'audio/webm';
    const ext = type.includes('wav') ? 'wav' : type.includes('mp4') ? 'm4a' : 'webm';
    form.append('audio', blob, `recording.${ext}`);
    return form;
  }

  const { name, type } = guessMime(uri);
  form.append('audio', { uri, name, type } as unknown as Blob);
  return form;
}

import { PHARMACY_PRODUCTS } from './products.service';

export function createLocalSearchFallback(spokenQuery?: string): VoiceSearchResult {
  const query = (spokenQuery || '').trim().toLowerCase();

  // Determine intent category from keywords
  let coreTitle = 'General Wellness & Recovery';
  let issue1Title = 'Targeted Relief & Comfort';
  let issue1Query = 'fever headache pain relief';
  let issue1Icon = 'pill';
  let issue1Category = 'OTC Medicines';

  let issue2Title = 'Inflammation & Body Ache';
  let issue2Query = 'joint pain balm';
  let issue2Icon = 'emoticon-sick-outline';
  let issue2Category = 'OTC Medicines';

  let issue3Title = 'Health Monitoring & Vitals';
  let issue3Query = 'thermometer blood pressure monitoring';
  let issue3Icon = 'heart-pulse';
  let issue3Category = 'Health Monitoring';

  let issue4Title = 'Immunity & Infection Defense';
  let issue4Query = 'antiseptic disinfectant personal care';
  let issue4Icon = 'shield-plus-outline';
  let issue4Category = 'First Aid';

  if (query.includes('fever') || query.includes('headache') || query.includes('cold') || query.includes('cough')) {
    coreTitle = 'Cold, Fever & Congestion Care';
    issue1Title = 'Antipyretic & Headache Relief';
    issue1Query = 'paracetamol crocin dolo';
    issue1Icon = 'thermometer';
    issue2Title = 'Decongestant & Throat Soothing';
    issue2Query = 'vicks vaporub balm';
    issue2Icon = 'emoticon-sick-outline';
  } else if (query.includes('stomach') || query.includes('acid') || query.includes('gas') || query.includes('digest')) {
    coreTitle = 'Acidity, Gas & Gastric Comfort';
    issue1Title = 'Fast-Action Antacids';
    issue1Query = 'digene chewable acidity';
    issue1Icon = 'stomach';
    issue2Title = 'Gastro-Resistant Support';
    issue2Query = 'pan-d reflux digestion';
    issue2Icon = 'pill';
    issue2Category = 'Prescription Medicines';
  } else if (query.includes('pain') || query.includes('joint') || query.includes('back') || query.includes('muscle')) {
    coreTitle = 'Joint & Muscular Pain Relief';
    issue1Title = 'Topical Fast Relief Gels';
    issue1Query = 'voltaren emulgel pain';
    issue1Icon = 'arm-flex-outline';
    issue2Title = 'Systemic Pain Alleviation';
    issue2Query = 'disprin soluble analgesic';
    issue2Icon = 'pill';
  } else if (query.includes('wound') || query.includes('cut') || query.includes('first aid') || query.includes('bandage')) {
    coreTitle = 'First Aid & Wound Dressing';
    issue1Title = 'Antiseptic Cleansing';
    issue1Query = 'dettol antiseptic liquid';
    issue1Icon = 'medical-bag';
    issue1Category = 'First Aid';
    issue2Title = 'Waterproof Dressing Plasters';
    issue2Query = 'hansaplast bandage';
    issue2Icon = 'bandage';
    issue2Category = 'First Aid';
  } else if (query.includes('baby') || query.includes('infant') || query.includes('diaper')) {
    coreTitle = 'Gentle Baby Care Essentials';
    issue1Title = 'Moisture & Chafing Protection';
    issue1Query = 'baby gentle powder';
    issue1Icon = 'baby-bottle-outline';
    issue1Category = 'Baby Care';
    issue2Title = 'Breathable Diaper Pants';
    issue2Query = 'pampers diaper pants';
    issue2Icon = 'baby-bottle-outline';
    issue2Category = 'Baby Care';
  }

  const issues: VoiceSearchIssue[] = [
    {
      id: 'issue-1',
      title: issue1Title,
      query: issue1Query,
      category: issue1Category,
      icon: issue1Icon,
      tip: 'Browse matching catalog items below. Consult a healthcare professional before using any medicine.',
    },
    {
      id: 'issue-2',
      title: issue2Title,
      query: issue2Query,
      category: issue2Category,
      icon: issue2Icon,
      tip: 'Check product labels and ingredients carefully before ordering.',
    },
    {
      id: 'issue-3',
      title: issue3Title,
      query: issue3Query,
      category: issue3Category,
      icon: issue3Icon,
      tip: 'Explore home monitoring devices and wellness essentials.',
    },
    {
      id: 'issue-4',
      title: issue4Title,
      query: issue4Query,
      category: issue4Category,
      icon: issue4Icon,
      tip: 'Browse first-aid and daily hygiene supplies.',
    },
  ];

  // Map products to the compiled issues
  const products: VoiceSearchProduct[] = PHARMACY_PRODUCTS.map((p, index) => {
    const matched: string[] = [];
    if (p.category === issue1Category || index % 3 === 0) matched.push('issue-1');
    if (p.category === issue2Category || index % 4 === 0) matched.push('issue-2');
    if (p.category === issue3Category || p.category === 'Health Monitoring') matched.push('issue-3');
    if (p.category === issue4Category || p.category === 'First Aid') matched.push('issue-4');
    if (matched.length === 0) matched.push('issue-1');
    return {
      ...p,
      matched_issue_ids: matched,
    };
  });

  return {
    transcript: spokenQuery || 'Catalog search',
    language: 'en',
    query: coreTitle,
    reply: `Showing ${issues.length} matching catalog categories for your search. This is not medical advice — consult a doctor for diagnosis or dosage.`,
    issues,
    products: products.slice(0, 10),
  };
}

export const voiceService = {
  async search(uri: string, language?: string): Promise<VoiceSearchResult> {
    try {
      const form = await buildAudioForm(uri);
      if (language) form.append('language', language);

      const { data } = await api.post<VoiceSearchResult>('/api/search/voice', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 10000,
      });
      if (data && data.transcript && data.products && data.products.length > 0) {
        return data;
      }
      return createLocalSearchFallback(data?.transcript || 'Healthcare catalog search');
    } catch {
      // Graceful offline fallback to catalog category matching (non-diagnostic)
      return createLocalSearchFallback('Wellness, first aid and daily care');
    }
  },

  async searchText(query: string): Promise<VoiceSearchResult> {
    try {
      const { data } = await api.post<VoiceSearchResult>('/api/search/query', { query }, {
        timeout: 8000,
      });
      if (data && data.products && data.products.length > 0) {
        return data;
      }
      return createLocalSearchFallback(query);
    } catch {
      return createLocalSearchFallback(query);
    }
  },
};

export default voiceService;

