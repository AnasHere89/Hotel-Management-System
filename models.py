from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import MinValueValidator
from decimal import Decimal

class UserManager(BaseUserManager):
    def create_user(self, username, email=None, password=None, **extra_fields):
        if not username:
            raise ValueError('Username is required')
        if email:
            email = self.normalize_email(email)
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('role', 'admin')
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(username, email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('employee', 'Employee'),
        ('customer', 'Customer'),
    )
    id = models.AutoField(primary_key=True, db_column='user_id')  # Maps to user_id
    username = models.CharField(max_length=150, unique=True)
    email = models.CharField(max_length=254, unique=True, null=True, blank=True)
    password = models.CharField(max_length=128)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')
    last_login = models.DateTimeField(null=True, blank=True)
    is_superuser = models.BooleanField(default=False)
    first_name = models.CharField(max_length=150, null=True, blank=True)
    last_name = models.CharField(max_length=150, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    
    objects = UserManager()
    
    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email']
    
    class Meta:
        db_table = 'Users'
        managed = True  # Changed to True so Django can manage
    
    def __str__(self):
        return f"{self.username} ({self.role})"


class Customer(models.Model):
    id = models.AutoField(primary_key=True, db_column='customer_id')
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='customer_profile', db_column='user_id')
    phone = models.CharField(max_length=20, null=True, blank=True)
    cnic = models.CharField(max_length=25, null=True, blank=True)
    address = models.TextField(null=True, blank=True)
    
    class Meta:
        db_table = 'Customer'
        managed = True
    
    def __str__(self):
        return f"{self.user.username} - {self.phone}"


class Employee(models.Model):
    id = models.AutoField(primary_key=True, db_column='employee_id')
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='employee_profile', db_column='user_id')
    phone = models.CharField(max_length=20, null=True, blank=True)
    cnic = models.CharField(max_length=25, null=True, blank=True)
    designation = models.CharField(max_length=50, null=True, blank=True)
    salary = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    class Meta:
        db_table = 'Employee'
        managed = True
    
    def __str__(self):
        return f"{self.user.username} - {self.designation}"


class Room(models.Model):
    ROOM_TYPES = (
        ('single', 'Single'),
        ('double', 'Double'),
        ('suite', 'Suite'),
    )
    id = models.AutoField(primary_key=True, db_column='room_id')
    room_number = models.CharField(max_length=20, unique=True)
    room_type = models.CharField(max_length=20, choices=ROOM_TYPES, null=True, blank=True)
    price_per_night = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))], null=True, blank=True)
    is_available = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'Room'
        managed = True
    
    def __str__(self):
        return f"Room {self.room_number} ({self.room_type})"


class Booking(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Confirmed', 'Confirmed'),
        ('Checked-In', 'Checked-In'),
        ('Checked-Out', 'Checked-Out'),
        ('Cancelled', 'Cancelled'),
    )
    id = models.AutoField(primary_key=True, db_column='booking_id')
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='bookings', db_column='customer_id')
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='bookings', db_column='room_id')
    check_in = models.DateField(null=True, blank=True)
    check_out = models.DateField(null=True, blank=True)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    
    class Meta:
        db_table = 'Booking'
        managed = True
    
    def __str__(self):
        return f"Booking #{self.id} - {self.customer.user.username}"
    
    def calculate_nights(self):
        if self.check_in and self.check_out:
            return (self.check_out - self.check_in).days
        return 0


class Payment(models.Model):
    PAYMENT_METHODS = (
        ('cash', 'Cash'),
        ('card', 'Card'),
        ('bank', 'Bank Transfer'),
        ('online', 'Online'),
    )
    id = models.AutoField(primary_key=True, db_column='payment_id')
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='payments', db_column='booking_id')
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='payments', db_column='customer_id')
    amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    payment_date = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    method = models.CharField(max_length=20, choices=PAYMENT_METHODS, null=True, blank=True)
    
    class Meta:
        db_table = 'Payment'
        managed = True
    
    def __str__(self):
        return f"Payment #{self.id} - Rs.{self.amount}"


class Service(models.Model):
    CATEGORY_CHOICES = (
        ('laundry', 'Laundry'),
        ('food', 'Food'),
        ('cleaning', 'Cleaning'),
        ('other', 'Other'),
    )
    id = models.AutoField(primary_key=True, db_column='service_id')
    name = models.CharField(max_length=50, null=True, blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    class Meta:
        db_table = 'Service'
        managed = True
    
    def __str__(self):
        return f"{self.name} (Rs.{self.price})"


class ServiceOrder(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Processing', 'Processing'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    )
    id = models.AutoField(primary_key=True, db_column='order_id')
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='service_orders', db_column='booking_id')
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='service_orders', db_column='service_id')
    quantity = models.PositiveIntegerField(default=1, null=True, blank=True)
    order_date = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    order_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending', null=True, blank=True)
    
    class Meta:
        db_table = 'ServiceOrder'
        managed = True
    
    def __str__(self):
        return f"Order #{self.id} - {self.service.name}"
    
    def get_total_price(self):
        if self.service and self.quantity:
            return self.service.price * self.quantity
        return 0