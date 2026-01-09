"""Admin for Notifications app."""

from django.contrib import admin
from django.utils.html import format_html
from .models import Notification, NotificationBatch, NotificationTemplate, DeviceToken


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'user_email', 'notification_type', 'title_truncated', 
        'priority_badge', 'is_read', 'delivery_status', 'created_at'
    ]
    list_filter = ['notification_type', 'priority', 'is_read', 'email_sent', 'push_sent', 'channel']
    search_fields = ['user__email', 'title', 'body']
    ordering = ['-created_at']
    readonly_fields = [
        'created_at', 'read_at', 'email_sent_at', 'push_sent_at',
        'websocket_sent'
    ]
    raw_id_fields = ['user', 'related_match', 'related_job', 'batch']
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('user', 'notification_type', 'title', 'body', 'link')
        }),
        ('Priority & Channel', {
            'fields': ('priority', 'channel')
        }),
        ('Related Objects', {
            'fields': ('related_match', 'related_job', 'metadata'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_read', 'is_archived', 'read_at')
        }),
        ('Delivery', {
            'fields': (
                'email_sent', 'email_sent_at',
                'push_sent', 'push_sent_at',
                'websocket_sent', 'batch'
            ),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User'
    user_email.admin_order_field = 'user__email'
    
    def title_truncated(self, obj):
        return obj.title[:50] + '...' if len(obj.title) > 50 else obj.title
    title_truncated.short_description = 'Title'
    
    def priority_badge(self, obj):
        colors = {
            'low': '#9ca3af',
            'normal': '#3b82f6',
            'high': '#f59e0b',
            'urgent': '#ef4444',
        }
        color = colors.get(obj.priority, '#9ca3af')
        return format_html(
            '<span style="background: {}; color: white; padding: 2px 8px; '
            'border-radius: 10px; font-size: 11px;">{}</span>',
            color, obj.priority.upper()
        )
    priority_badge.short_description = 'Priority'
    
    def delivery_status(self, obj):
        icons = []
        if obj.websocket_sent:
            icons.append('🔔')
        if obj.email_sent:
            icons.append('📧')
        if obj.push_sent:
            icons.append('📱')
        return ' '.join(icons) if icons else '—'
    delivery_status.short_description = 'Delivered'
    
    actions = ['mark_as_read', 'mark_as_unread', 'resend_email']
    
    @admin.action(description='Mark selected notifications as read')
    def mark_as_read(self, request, queryset):
        from django.utils import timezone
        updated = queryset.update(is_read=True, read_at=timezone.now())
        self.message_user(request, f'{updated} notifications marked as read.')
    
    @admin.action(description='Mark selected notifications as unread')
    def mark_as_unread(self, request, queryset):
        updated = queryset.update(is_read=False, read_at=None)
        self.message_user(request, f'{updated} notifications marked as unread.')
    
    @admin.action(description='Resend email for selected notifications')
    def resend_email(self, request, queryset):
        from .tasks import send_notification_email
        count = 0
        for notification in queryset:
            notification.email_sent = False
            notification.save(update_fields=['email_sent'])
            send_notification_email.delay(notification.id)
            count += 1
        self.message_user(request, f'Queued {count} emails for resending.')


@admin.register(NotificationBatch)
class NotificationBatchAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'user_email', 'frequency', 'status_badge', 
        'notification_count', 'period_start', 'period_end', 'sent_at'
    ]
    list_filter = ['frequency', 'status']
    search_fields = ['user__email']
    ordering = ['-created_at']
    readonly_fields = ['notification_count', 'sent_at', 'created_at', 'updated_at']
    raw_id_fields = ['user']
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User'
    
    def status_badge(self, obj):
        colors = {
            'pending': '#f59e0b',
            'processing': '#3b82f6',
            'sent': '#10b981',
            'failed': '#ef4444',
        }
        color = colors.get(obj.status, '#9ca3af')
        return format_html(
            '<span style="background: {}; color: white; padding: 2px 8px; '
            'border-radius: 10px; font-size: 11px;">{}</span>',
            color, obj.status.upper()
        )
    status_badge.short_description = 'Status'
    
    actions = ['retry_failed_batches']
    
    @admin.action(description='Retry failed batches')
    def retry_failed_batches(self, request, queryset):
        from .tasks import send_digest_email
        count = 0
        for batch in queryset.filter(status='failed'):
            batch.status = 'pending'
            batch.error_message = ''
            batch.save(update_fields=['status', 'error_message'])
            send_digest_email.delay(batch.id)
            count += 1
        self.message_user(request, f'Retrying {count} failed batches.')


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    list_display = [
        'notification_type', 'title_template', 'default_priority',
        'default_channel', 'can_be_batched', 'is_active'
    ]
    list_filter = ['is_active', 'default_priority', 'can_be_batched']
    search_fields = ['notification_type', 'title_template']


@admin.register(DeviceToken)
class DeviceTokenAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'user_email', 'platform', 'device_name', 
        'is_active', 'last_used_at', 'created_at'
    ]
    list_filter = ['platform', 'is_active']
    search_fields = ['user__email', 'device_name', 'device_id']
    ordering = ['-created_at']
    readonly_fields = ['last_used_at', 'created_at', 'updated_at']
    raw_id_fields = ['user']
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User'
    
    actions = ['deactivate_tokens', 'activate_tokens']
    
    @admin.action(description='Deactivate selected tokens')
    def deactivate_tokens(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} tokens deactivated.')
    
    @admin.action(description='Activate selected tokens')
    def activate_tokens(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} tokens activated.')
