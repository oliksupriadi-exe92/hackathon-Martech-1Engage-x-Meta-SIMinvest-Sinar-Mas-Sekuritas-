/** Timeline component */

import { cn, formatDate } from '@/utils/helpers';
import type { FunnelEvent, WhatsAppMessage, RecoveryAction, AuditLog } from '@/types/api';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import {
  Smartphone,
  Shield,
  FileText,
  Clock,
  CheckCircle,
  ArrowRight
} from 'lucide-react';

export type TimelineItemType = 'event' | 'message' | 'action' | 'audit';

export interface TimelineItem {
  id: string;
  type: TimelineItemType;
  timestamp: string;
  title: string;
  description?: string;
  metadata?: Record<string, unknown>;
  source?: string;
  status?: 'success' | 'pending' | 'failed' | 'info';
  icon?: React.ReactNode;
  isInternal?: boolean;
}

export interface TimelineProps {
  items: TimelineItem[];
  variant?: 'case' | 'chat' | 'audit';
  className?: string;
  maxItems?: number;
  onLoadMore?: () => void;
  hasMore?: boolean;
}

function getEventIcon(eventName: string) {
  if (eventName.includes('kyc')) return <FileText className="h-4 w-4" />;
  if (eventName.includes('funding')) return <Shield className="h-4 w-4" />;
  if (eventName.includes('transaction')) return <CheckCircle className="h-4 w-4" />;
  if (eventName.includes('install') || eventName.includes('homepage')) return <Smartphone className="h-4 w-4" />;
  return <Clock className="h-4 w-4" />;
}

function getStatusColor(status: TimelineItem['status']) {
  switch (status) {
    case 'success': return 'text-emerald-600 bg-emerald-50';
    case 'pending': return 'text-amber-600 bg-amber-50';
    case 'failed': return 'text-red-600 bg-red-50';
    default: return 'text-slate-600 bg-slate-50';
  }
}

export function Timeline({ items, className, maxItems, onLoadMore, hasMore }: TimelineProps) {
  const displayItems = maxItems ? items.slice(0, maxItems) : items;
  const remainingCount = maxItems && items.length > maxItems ? items.length - maxItems : 0;

  return (
    <div className={cn('space-y-4', className)}>
      {displayItems.map((item, index) => (
        <div key={item.id} className="relative">
          {/* Timeline line */}
          {index < displayItems.length - 1 && (
            <div className="absolute left-3 top-10 bottom-0 w-0.5 bg-slate-200" aria-hidden="true" />
          )}

          <div className="relative flex gap-3">
            {/* Timeline dot */}
            <div className={cn('relative flex-shrink-0 w-6 h-6 rounded-full flex items-center justify-center z-10',
              item.isInternal ? 'bg-orange-100 border-2 border-orange-300' : 'bg-white border-2 border-slate-200'
            )}>
              {item.icon || (
                <div className={cn('w-2 h-2 rounded-full',
                  item.status === 'success' && 'bg-emerald-500',
                  item.status === 'pending' && 'bg-amber-500',
                  item.status === 'failed' && 'bg-red-500',
                  item.status === 'info' && 'bg-blue-500',
                  'bg-slate-400'
                )} />
              )}
            </div>

            {/* Content */}
            <div className="flex-1 min-w-0 pt-1 pb-4">
              <div className={cn('p-3 rounded-lg bg-white border',
                item.isInternal ? 'border-orange-200 bg-orange-50' : 'border-slate-100'
              )}>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1 flex-wrap">
                      <span className="font-medium text-slate-900">{item.title}</span>
                      {item.source && (
                        <span className="text-xs text-slate-500 px-2 py-0.5 rounded bg-slate-100">{item.source}</span>
                      )}
                      {item.isInternal && (
                        <Badge variant="neutral" className="bg-orange-100 text-orange-700 text-xs">
                          Internal
                        </Badge>
                      )}
                    </div>
                    <p className="text-sm text-slate-600">{formatDate(item.timestamp, { time: true })}</p>
                    {item.description && (
                      <p className="mt-1 text-sm text-slate-700">{item.description}</p>
                    )}
                    {item.metadata && Object.keys(item.metadata).length > 0 && (
                      <details className="mt-2">
                        <summary className="text-xs text-slate-500 cursor-pointer hover:text-slate-700">
                          Lihat detail metadata
                        </summary>
                        <pre className="mt-1 p-2 text-xs bg-slate-50 rounded overflow-auto">
                          {JSON.stringify(item.metadata, null, 2)}
                        </pre>
                      </details>
                    )}
                  </div>
                  <div className="flex-shrink-0 text-right">
                    <span className={cn('inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium', getStatusColor(item.status))}>
                      {item.status === 'success' && 'Berhasil'}
                      {item.status === 'pending' && 'Menunggu'}
                      {item.status === 'failed' && 'Gagal'}
                      {item.status === 'info' && 'Info'}
                      {item.status === undefined && ''}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      ))}

      {remainingCount > 0 && onLoadMore && (
        <div className="text-center pt-4">
          <Button variant="ghost" size="sm" onClick={onLoadMore}>
            Tampilkan {remainingCount} item lagi
            <ArrowRight className="h-4 w-4 ml-1" />
          </Button>
        </div>
      )}

      {hasMore && !onLoadMore && remainingCount === 0 && items.length > 0 && (
        <p className="text-center text-sm text-slate-500 py-4">
          {items.length} item timeline
        </p>
      )}

      {items.length === 0 && (
        <div className="text-center py-8 text-slate-500">
          <Clock className="h-10 w-10 mx-auto text-slate-300 mb-2" />
          <p>Belum ada aktivitas</p>
        </div>
      )}
    </div>
  );
}

/** Helper to convert API data to TimelineItems */
export function convertToTimelineItems(
  funnelEvents: FunnelEvent[] = [],
  messages: WhatsAppMessage[] = [],
  recoveryActions: RecoveryAction[] = [],
  auditLogs: AuditLog[] = []
): TimelineItem[] {
  const items: TimelineItem[] = [];

  // Funnel events
  funnelEvents.forEach(event => {
    items.push({
      id: event.id,
      type: 'event',
      timestamp: event.event_timestamp,
      title: event.event_name.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
      description: event.event_data ? JSON.stringify(event.event_data) : undefined,
      source: event.source,
      status: 'success',
      icon: getEventIcon(event.event_name),
      metadata: event.event_data,
    });
  });

  // Messages
  messages.forEach(msg => {
    items.push({
      id: msg.id,
      type: 'message',
      timestamp: msg.sent_at,
      title: `Pesan ${msg.direction === 'inbound' ? 'Masuk' : 'Keluar'} - ${msg.sender_type}`,
      description: msg.content,
      source: msg.sender_type,
      status: msg.delivery_status === 'delivered' ? 'success' : msg.delivery_status === 'failed' ? 'failed' : 'pending',
      isInternal: msg.is_internal,
      metadata: msg.metadata,
    });
  });

  // Recovery actions
  recoveryActions.forEach(action => {
    items.push({
      id: action.id,
      type: 'action',
      timestamp: action.created_at,
      title: `Aksi: ${action.action_type}`,
      description: action.description,
      source: action.actor_type,
      status: 'success',
      isInternal: action.actor_type === 'staff' || action.actor_type === 'system',
      metadata: action.metadata,
    });
  });

  // Audit logs
  auditLogs.forEach(log => {
    items.push({
      id: log.id,
      type: 'audit',
      timestamp: log.created_at,
      title: `Audit: ${log.action}`,
      description: log.description,
      source: log.actor_type,
      status: 'info',
      isInternal: true,
      metadata: { oldValue: log.old_value, newValue: log.new_value },
    });
  });

  // Sort by timestamp descending (newest first)
  return items.sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime());
}