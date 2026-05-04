from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q, Sum, Count
from datetime import date, datetime
from .models import *
from .forms import *


def index(request):
    context = {
        'total_rooms': Room.objects.count(),
        'available_rooms': Room.objects.filter(is_available=True).count(),
        'total_bookings': Booking.objects.count(),
        'total_customers': Customer.objects.count(),
        'total_employees': Employee.objects.count(),
    }
    return render(request, 'playground/index.html', context)


def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'Registration successful! Please login.')
            return redirect('login')
    else:
        form = UserRegistrationForm()
    return render(request, 'playground/register.html', {'form': form})


def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('index')
        else:
            messages.error(request, 'Invalid username or password')
    return render(request, 'playground/login.html')


def user_logout(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


# ROOM VIEWS
@login_required
def room_list(request):
    rooms = Room.objects.all()
    
    # Get filter parameters
    room_type = request.GET.get('room_type', '')
    available = request.GET.get('available', '')
    
    # Apply filters
    if room_type:
        rooms = rooms.filter(room_type=room_type)
    if available == 'true':
        rooms = rooms.filter(is_available=True)
    
    # Get all room types for dropdown
    room_types = Room.ROOM_TYPES
    
    context = {
        'rooms': rooms,
        'room_types': room_types,
        'selected_room_type': room_type,
        'selected_available': available,
    }
    return render(request, 'playground/room_list.html', context)


@login_required
def add_room(request):
    if request.method == 'POST':
        form = RoomForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Room added successfully!')
            return redirect('room_list')
    else:
        form = RoomForm()
    return render(request, 'playground/room_form.html', {'form': form, 'title': 'Add Room'})


@login_required
def edit_room(request, pk):
    room = get_object_or_404(Room, pk=pk)
    if request.method == 'POST':
        form = RoomForm(request.POST, instance=room)
        if form.is_valid():
            form.save()
            messages.success(request, 'Room updated successfully!')
            return redirect('room_list')
    else:
        form = RoomForm(instance=room)
    return render(request, 'playground/room_form.html', {'form': form, 'title': 'Edit Room'})


@login_required
def delete_room(request, pk):
    room = get_object_or_404(Room, pk=pk)
    if request.method == 'POST':
        room.delete()
        messages.success(request, 'Room deleted successfully!')
        return redirect('room_list')
    return render(request, 'playground/confirm_delete.html', {'object': room, 'type': 'Room'})


# BOOKING VIEWS
@login_required
def booking_list(request):
    if hasattr(request.user, 'customer_profile'):
        bookings = Booking.objects.filter(customer=request.user.customer_profile)
    else:
        bookings = Booking.objects.all()
    
    # Get filter parameter
    status = request.GET.get('status', '')
    
    # Apply status filter
    if status:
        bookings = bookings.filter(status=status)
    
    # Get all status choices for dropdown
    status_choices = Booking.STATUS_CHOICES
    
    context = {
        'bookings': bookings,
        'status_choices': status_choices,
        'selected_status': status,
    }
    return render(request, 'playground/booking_list.html', context)


@login_required
def create_booking(request):
    if not hasattr(request.user, 'customer_profile'):
        messages.error(request, 'Only customers can create bookings!')
        return redirect('index')
    
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.customer = request.user.customer_profile
            
            # Validate dates
            if booking.check_out <= booking.check_in:
                messages.error(request, 'Check-out date must be after check-in date!')
                return render(request, 'playground/booking_form.html', {'form': form})
            
            # Calculate total price
            nights = (booking.check_out - booking.check_in).days
            booking.total_price = booking.room.price_per_night * nights
            
            # Mark room as unavailable
            booking.room.is_available = False
            booking.room.save()
            
            booking.save()
            messages.success(request, f'Booking created! Total: Rs.{booking.total_price} for {nights} nights')
            return redirect('booking_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = BookingForm()
    
    return render(request, 'playground/booking_form.html', {'form': form})


@login_required
def booking_detail(request, pk):
    """View booking details and ordered services"""
    booking = get_object_or_404(Booking, pk=pk)
    
    # Check permissions
    if hasattr(request.user, 'customer_profile'):
        if booking.customer != request.user.customer_profile:
            messages.error(request, 'You can only view your own bookings!')
            return redirect('booking_list')
    
    # Get service orders for this booking
    service_orders = ServiceOrder.objects.filter(booking=booking)
    
    # Calculate total service cost
    total_service_cost = sum([order.get_total_price() for order in service_orders])
    
    context = {
        'booking': booking,
        'service_orders': service_orders,
        'total_service_cost': total_service_cost,
    }
    return render(request, 'playground/booking_detail.html', context)


@login_required
def order_service(request, booking_id):
    """Order a service for a booking"""
    booking = get_object_or_404(Booking, pk=booking_id)
    
    # Check permissions
    if hasattr(request.user, 'customer_profile'):
        if booking.customer != request.user.customer_profile:
            messages.error(request, 'You can only order services for your own bookings!')
            return redirect('booking_list')
    
    if request.method == 'POST':
        form = ServiceOrderForm(request.POST)
        if form.is_valid():
            service_order = form.save(commit=False)
            service_order.booking = booking
            service_order.save()
            
            total_price = service_order.get_total_price()
            messages.success(request, f'Service ordered! Total: Rs.{total_price}')
            return redirect('booking_detail', pk=booking_id)
    else:
        form = ServiceOrderForm()
    
    context = {
        'form': form,
        'booking': booking,
    }
    return render(request, 'playground/service_order_form.html', context)


@login_required
def cancel_service_order(request, pk):
    """Cancel a service order"""
    service_order = get_object_or_404(ServiceOrder, pk=pk)
    booking_id = service_order.booking.id
    
    # Check permissions
    if hasattr(request.user, 'customer_profile'):
        if service_order.booking.customer != request.user.customer_profile:
            messages.error(request, 'You can only cancel your own service orders!')
            return redirect('booking_list')
    
    if request.method == 'POST':
        service_order.order_status = 'Cancelled'
        service_order.save()
        messages.success(request, 'Service order cancelled!')
        return redirect('booking_detail', pk=booking_id)
    
    return render(request, 'playground/confirm_delete.html', {
        'object': service_order,
        'type': 'Service Order',
        'return_url': 'booking_detail',
        'return_id': booking_id
    })


@login_required
def cancel_booking(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        booking.status = 'Cancelled'
        booking.room.is_available = True
        booking.room.save()
        booking.save()
        messages.success(request, 'Booking cancelled successfully!')
        return redirect('booking_list')
    return render(request, 'playground/confirm_delete.html', {'object': booking, 'type': 'Booking'})


# CUSTOMER VIEWS
@login_required
def customer_list(request):
    customers = Customer.objects.all()
    
    # Get search parameter
    search = request.GET.get('search', '')
    
    # Apply search
    if search:
        customers = customers.filter(
            Q(user__username__icontains=search) |
            Q(phone__icontains=search) |
            Q(cnic__icontains=search)
        )
    
    context = {
        'customers': customers,
        'search_query': search,
    }
    return render(request, 'playground/customer_list.html', context)


# EMPLOYEE VIEWS
@login_required
def employee_list(request):
    # Only admin can view employees
    if request.user.role != 'admin':
        messages.error(request, 'Only admins can view employees!')
        return redirect('index')
    
    employees = Employee.objects.all()
    
    # Get search parameter
    search = request.GET.get('search', '')
    
    # Apply search
    if search:
        employees = employees.filter(
            Q(user__username__icontains=search) |
            Q(designation__icontains=search) |
            Q(phone__icontains=search)
        )
    
    context = {
        'employees': employees,
        'search_query': search,
    }
    return render(request, 'playground/employee_list.html', context)


@login_required
def add_employee(request):
    # Only admin can add employees
    if request.user.role != 'admin':
        messages.error(request, 'Only admins can add employees!')
        return redirect('index')
    
    if request.method == 'POST':
        form = EmployeeRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Employee added successfully!')
            return redirect('employee_list')
    else:
        form = EmployeeRegistrationForm()
    
    return render(request, 'playground/employee_form.html', {'form': form, 'title': 'Add Employee'})


@login_required
def edit_employee(request, pk):
    # Only admin can edit employees
    if request.user.role != 'admin':
        messages.error(request, 'Only admins can edit employees!')
        return redirect('index')
    
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        form = EmployeeUpdateForm(request.POST, instance=employee)
        if form.is_valid():
            form.save()
            messages.success(request, 'Employee updated successfully!')
            return redirect('employee_list')
    else:
        form = EmployeeUpdateForm(instance=employee)
    
    return render(request, 'playground/employee_form.html', {'form': form, 'title': 'Edit Employee'})


@login_required
def delete_employee(request, pk):
    # Only admin can delete employees
    if request.user.role != 'admin':
        messages.error(request, 'Only admins can delete employees!')
        return redirect('index')
    
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        user = employee.user
        employee.delete()
        user.delete()
        messages.success(request, 'Employee deleted successfully!')
        return redirect('employee_list')
    
    return render(request, 'playground/confirm_delete.html', {'object': employee, 'type': 'Employee'})


# SERVICE VIEWS
@login_required
def service_list(request):
    services = Service.objects.all()
    
    # Get filter parameter
    category = request.GET.get('category', '')
    
    # Apply filter
    if category:
        services = services.filter(category=category)
    
    # Get all categories for dropdown
    categories = Service.CATEGORY_CHOICES
    
    context = {
        'services': services,
        'categories': categories,
        'selected_category': category,
    }
    return render(request, 'playground/service_list.html', context)


@login_required
def add_service(request):
    if request.method == 'POST':
        form = ServiceForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Service added successfully!')
            return redirect('service_list')
    else:
        form = ServiceForm()
    return render(request, 'playground/service_form.html', {'form': form, 'title': 'Add Service'})


@login_required
def edit_service(request, pk):
    service = get_object_or_404(Service, pk=pk)
    if request.method == 'POST':
        form = ServiceForm(request.POST, instance=service)
        if form.is_valid():
            form.save()
            messages.success(request, 'Service updated successfully!')
            return redirect('service_list')
    else:
        form = ServiceForm(instance=service)
    return render(request, 'playground/service_form.html', {'form': form, 'title': 'Edit Service'})


@login_required
def delete_service(request, pk):
    service = get_object_or_404(Service, pk=pk)
    if request.method == 'POST':
        service.delete()
        messages.success(request, 'Service deleted successfully!')
        return redirect('service_list')
    return render(request, 'playground/confirm_delete.html', {'object': service, 'type': 'Service'})


# API ENDPOINTS
@login_required
def api_rooms(request):
    rooms = list(Room.objects.values())
    return JsonResponse(rooms, safe=False)


@login_required
def api_bookings(request):
    bookings = list(Booking.objects.values())
    return JsonResponse(bookings, safe=False)