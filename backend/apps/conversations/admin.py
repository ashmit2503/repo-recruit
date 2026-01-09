"""Admin configuration for Hiring Conversations."""

from django.contrib import admin
from .models import HiringConversation, ConversationMessage, ConversationEvent


class ConversationMessageInline(admin.TabularInline):
    model = ConversationMessage
    extra = 0
    readonly_fields = ['sender_type', 'message_type', 'subject', 'body', 'is_read', 'created_at']
    can_delete = False
    
    def has_add_permission(self, request, obj=None):
        return False


class ConversationEventInline(admin.TabularInline):
    model = ConversationEvent
    extra = 0
    readonly_fields = ['event_type', 'actor_type', 'metadata', 'created_at']
    can_delete = False
    ordering = ['-created_at']
    
    def has_add_permission(self, request, obj=None):
        return False


@admin.register(HiringConversation)
class HiringConversationAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'developer_name', 'job_title', 'company_name', 
        'state', 'initiation_type', 'message_count', 'created_at'
    ]
    list_filter = ['state', 'initiation_type', 'hiring_phase', 'created_at']
    search_fields = [
        'developer__github_username', 'developer__full_name',
        'job__title', 'company__name'
    ]
    readonly_fields = [
        'created_at', 'updated_at', 'communication_opened_at',
        'interest_expressed_at', 'shortlisted_at', 'closed_at'
    ]
    raw_id_fields = ['job', 'company', 'developer', 'match']
    inlines = [ConversationMessageInline, ConversationEventInline]
    
    fieldsets = (
        ('Participants', {
            'fields': ('job', 'company', 'developer', 'match')
        }),
        ('State', {
            'fields': ('state', 'initiation_type', 'hiring_phase', 'close_reason')
        }),
        ('Message Stats', {
            'fields': ('message_count', 'developer_unread_count', 'company_unread_count', 
                      'last_message_at', 'last_message_by')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'interest_expressed_at', 
                      'shortlisted_at', 'communication_opened_at', 'closed_at'),
            'classes': ('collapse',)
        }),
        ('Notes', {
            'fields': ('company_notes', 'developer_notes', 'metadata'),
            'classes': ('collapse',)
        }),
    )
    
    def developer_name(self, obj):
        return obj.developer.github_username or obj.developer.full_name or f"Dev#{obj.developer.id}"
    developer_name.short_description = 'Developer'
    
    def job_title(self, obj):
        return obj.job.title
    job_title.short_description = 'Job'
    
    def company_name(self, obj):
        return obj.company.name
    company_name.short_description = 'Company'


@admin.register(ConversationMessage)
class ConversationMessageAdmin(admin.ModelAdmin):
    list_display = ['id', 'conversation', 'sender_type', 'message_type', 'is_read', 'created_at']
    list_filter = ['sender_type', 'message_type', 'is_read', 'created_at']
    search_fields = ['body', 'subject']
    readonly_fields = ['created_at', 'updated_at', 'read_at', 'delivered_at']
    raw_id_fields = ['conversation']


@admin.register(ConversationEvent)
class ConversationEventAdmin(admin.ModelAdmin):
    list_display = ['id', 'conversation', 'event_type', 'actor_type', 'created_at']
    list_filter = ['event_type', 'actor_type', 'created_at']
    readonly_fields = ['created_at']
    raw_id_fields = ['conversation']
