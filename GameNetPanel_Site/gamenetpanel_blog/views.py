from django.shortcuts import render, get_object_or_404

from .models import Post


def blog_list(request):
    """نمایش لیست همه پستهای وبلاگ"""
    posts = Post.objects.all().order_by('-created_at')
    return render(request, 'blog_list.html', {'posts': posts})


def post_detail(request, pk):
    """نمایش جزئیات یک پست"""
    post = get_object_or_404(Post, pk=pk)
    return render(request, 'post_detail.html', {'post': post})
