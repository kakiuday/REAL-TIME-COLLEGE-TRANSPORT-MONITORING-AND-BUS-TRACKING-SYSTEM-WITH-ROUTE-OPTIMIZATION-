"""
Real-Time College Transport Monitoring and Bus Tracking System
Main Backend Module with Route Optimization and ETA Prediction
"""

import json
import math
import random
import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Tuple
import numpy as np
from collections import defaultdict
import heapq


class GPSLocation:
    """Represents a GPS location with latitude and longitude"""
    
    def __init__(self, lat: float, lon: float, timestamp: datetime = None):
        self.lat = lat
        self.lon = lon
        self.timestamp = timestamp or datetime.now()
    
    def distance_to(self, other: 'GPSLocation') -> float:
        """Calculate distance to another location using Haversine formula (in km)"""
        R = 6371  # Earth's radius in kilometers
        
        lat1, lon1 = math.radians(self.lat), math.radians(self.lon)
        lat2, lon2 = math.radians(other.lat), math.radians(other.lon)
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        return R * c
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'latitude': self.lat,
            'longitude': self.lon,
            'timestamp': self.timestamp.isoformat()
        }


class Route:
    """Represents a bus route with multiple stops"""
    
    def __init__(self, route_id: str, name: str, stops: List[GPSLocation]):
        self.route_id = route_id
        self.name = name
        self.stops = stops
        self.total_distance = self._calculate_total_distance()
    
    def _calculate_total_distance(self) -> float:
        """Calculate total distance of the route"""
        total = 0
        for i in range(len(self.stops) - 1):
            total += self.stops[i].distance_to(self.stops[i + 1])
        return total
    
    def get_stop_by_index(self, index: int) -> GPSLocation:
        """Get a stop by index"""
        if 0 <= index < len(self.stops):
            return self.stops[index]
        return None
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'route_id': self.route_id,
            'name': self.name,
            'stops': [stop.to_dict() for stop in self.stops],
            'total_distance': self.total_distance
        }


class Bus:
    """Represents a bus in the system"""
    
    def __init__(self, bus_id: str, route: Route, capacity: int = 50):
        self.bus_id = bus_id
        self.route = route
        self.capacity = capacity
        self.current_location = route.stops[0]
        self.current_stop_index = 0
        self.passengers_on_board = 0
        self.speed = 0  # km/h
        self.status = "scheduled"  # scheduled, in_transit, at_stop, completed
        self.departure_time = datetime.now()
        self.location_history = [self.current_location]
    
    def update_location(self, new_location: GPSLocation):
        """Update bus location"""
        self.current_location = new_location
        self.location_history.append(new_location)
    
    def move_to_next_stop(self):
        """Move bus to next stop"""
        if self.current_stop_index < len(self.route.stops) - 1:
            self.current_stop_index += 1
            self.current_location = self.route.stops[self.current_stop_index]
            self.status = "at_stop"
    
    def depart_from_stop(self):
        """Bus departs from current stop"""
        self.status = "in_transit"
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'bus_id': self.bus_id,
            'route_id': self.route.route_id,
            'current_location': self.current_location.to_dict(),
            'current_stop_index': self.current_stop_index,
            'passengers_on_board': self.passengers_on_board,
            'capacity': self.capacity,
            'speed': self.speed,
            'status': self.status,
            'departure_time': self.departure_time.isoformat()
        }


class RouteOptimizer:
    """Implements route optimization algorithms"""
    
    @staticmethod
    def calculate_shortest_path(stops: List[GPSLocation]) -> List[int]:
        """
        Calculate shortest path visiting all stops using nearest neighbor heuristic
        Returns: List of stop indices in optimized order
        """
        n = len(stops)
        if n <= 1:
            return list(range(n))
        
        unvisited = set(range(1, n))
        path = [0]
        current = 0
        
        while unvisited:
            nearest = min(unvisited, 
                         key=lambda x: stops[current].distance_to(stops[x]))
            path.append(nearest)
            unvisited.remove(nearest)
            current = nearest
        
        return path
    
    @staticmethod
    def calculate_route_distance(stops: List[GPSLocation], path: List[int]) -> float:
        """Calculate total distance for a given path"""
        total = 0
        for i in range(len(path) - 1):
            total += stops[path[i]].distance_to(stops[path[i + 1]])
        return total
    
    @staticmethod
    def optimize_with_constraints(stops: List[GPSLocation], 
                                 max_time: float = 120) -> Tuple[List[int], float]:
        """
        Optimize route with time constraint
        Returns: (optimized path, total distance)
        """
        # Use nearest neighbor heuristic
        path = RouteOptimizer.calculate_shortest_path(stops)
        distance = RouteOptimizer.calculate_route_distance(stops, path)
        
        # Try 2-opt improvements
        improved = True
        iterations = 0
        max_iterations = 100
        
        while improved and iterations < max_iterations:
            improved = False
            iterations += 1
            
            for i in range(1, len(path) - 2):
                for j in range(i + 1, len(path)):
                    # Calculate current distance
                    current_dist = (stops[path[i-1]].distance_to(stops[path[i]]) +
                                  stops[path[j]].distance_to(stops[path[(j+1) % len(path)]]))
                    
                    # Calculate new distance after swap
                    new_dist = (stops[path[i-1]].distance_to(stops[path[j]]) +
                              stops[path[i]].distance_to(stops[path[(j+1) % len(path)]]))
                    
                    if new_dist < current_dist:
                        path[i:j+1] = reversed(path[i:j+1])
                        distance = RouteOptimizer.calculate_route_distance(stops, path)
                        improved = True
                        break
                if improved:
                    break
        
        return path, distance


class ETAPredictor:
    """Predicts estimated time of arrival using historical data and traffic patterns"""
    
    def __init__(self):
        self.historical_data = []
        self.traffic_patterns = defaultdict(list)
        self.average_speed = 25  # km/h (typical college campus speed)
    
    def add_historical_trip(self, distance: float, time_taken: float, 
                           hour_of_day: int, day_of_week: int):
        """Add historical trip data"""
        self.historical_data.append({
            'distance': distance,
            'time': time_taken,
            'hour': hour_of_day,
            'day': day_of_week,
            'speed': distance / (time_taken / 60) if time_taken > 0 else 0
        })
        self.traffic_patterns[(hour_of_day, day_of_week)].append(time_taken)
    
    def predict_eta(self, current_location: GPSLocation, 
                   destination: GPSLocation,
                   current_time: datetime = None) -> Tuple[datetime, float]:
        """
        Predict ETA to destination
        Returns: (estimated_arrival_time, confidence_score)
        """
        if current_time is None:
            current_time = datetime.now()
        
        distance = current_location.distance_to(destination)
        hour = current_time.hour
        day = current_time.weekday()
        
        # Get historical data for this time period
        relevant_trips = [d for d in self.historical_data 
                         if d['hour'] == hour and d['day'] == day]
        
        if relevant_trips:
            # Calculate average speed from historical data
            avg_speed = np.mean([d['speed'] for d in relevant_trips])
            # Apply traffic factor (peak hours have lower speeds)
            if hour in [8, 9, 17, 18]:  # Peak hours
                avg_speed *= 0.8
            elif hour in [12, 13]:  # Lunch time
                avg_speed *= 0.9
        else:
            avg_speed = self.average_speed
        
        # Calculate time needed
        time_needed_minutes = (distance / avg_speed) * 60 if avg_speed > 0 else 0
        
        # Add buffer for stops (assume 2 minutes per stop)
        estimated_stops = max(1, int(distance / 2))
        time_needed_minutes += estimated_stops * 2
        
        # Calculate ETA
        eta = current_time + timedelta(minutes=time_needed_minutes)
        
        # Calculate confidence (0-1)
        if relevant_trips:
            confidence = min(1.0, len(relevant_trips) / 10)
        else:
            confidence = 0.5
        
        return eta, confidence
    
    def predict_eta_for_route(self, bus: Bus, 
                             current_time: datetime = None) -> Dict[int, Tuple[datetime, float]]:
        """Predict ETA for all remaining stops on the route"""
        if current_time is None:
            current_time = datetime.now()
        
        etas = {}
        current_loc = bus.current_location
        elapsed_time = 0
        
        for i in range(bus.current_stop_index, len(bus.route.stops)):
            stop = bus.route.stops[i]
            distance = current_loc.distance_to(stop)
            
            # Estimate time to this stop
            avg_speed = 25  # km/h
            time_to_stop = (distance / avg_speed) * 60 + 2  # 2 min stop time
            
            eta_time = current_time + timedelta(minutes=elapsed_time + time_to_stop)
            confidence = 0.85
            
            etas[i] = (eta_time, confidence)
            
            elapsed_time += time_to_stop
            current_loc = stop
        
        return etas


class TrafficSimulator:
    """Simulates traffic conditions and delays"""
    
    def __init__(self):
        self.congestion_level = 0  # 0-1, where 1 is maximum congestion
        self.incidents = []  # List of traffic incidents
    
    def set_congestion(self, hour: int, day: int) -> float:
        """Set congestion level based on time of day"""
        # Peak hours: 8-9 AM, 5-6 PM
        if hour in [8, 9, 17, 18]:
            self.congestion_level = 0.7
        # Moderate: 10-12, 2-4
        elif hour in [10, 11, 12, 14, 15, 16]:
            self.congestion_level = 0.4
        # Low: other times
        else:
            self.congestion_level = 0.1
        
        # Weekends have lower congestion
        if day >= 5:  # Saturday, Sunday
            self.congestion_level *= 0.5
        
        return self.congestion_level
    
    def add_incident(self, location: GPSLocation, severity: float, 
                    duration_minutes: int):
        """Add a traffic incident"""
        self.incidents.append({
            'location': location,
            'severity': severity,  # 0-1
            'duration': duration_minutes,
            'timestamp': datetime.now()
        })
    
    def get_delay_factor(self, location: GPSLocation) -> float:
        """Get delay factor for a location (1.0 = no delay, >1.0 = delay)"""
        delay = 1.0
        
        # Base delay from congestion
        delay += self.congestion_level * 0.5
        
        # Additional delay from incidents
        for incident in self.incidents:
            if location.distance_to(incident['location']) < 1:  # Within 1 km
                delay += incident['severity'] * 0.3
        
        return delay


class BusTrackingSystem:
    """Main bus tracking system integrating all components"""
    
    def __init__(self, db_path: str = ':memory:'):
        self.db_path = db_path
        self.buses: Dict[str, Bus] = {}
        self.routes: Dict[str, Route] = {}
        self.optimizer = RouteOptimizer()
        self.eta_predictor = ETAPredictor()
        self.traffic_simulator = TrafficSimulator()
        self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS buses (
                bus_id TEXT PRIMARY KEY,
                route_id TEXT,
                current_lat REAL,
                current_lon REAL,
                status TEXT,
                passengers INT,
                timestamp DATETIME
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS routes (
                route_id TEXT PRIMARY KEY,
                name TEXT,
                stops_json TEXT,
                total_distance REAL
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trip_history (
                trip_id TEXT PRIMARY KEY,
                bus_id TEXT,
                route_id TEXT,
                start_time DATETIME,
                end_time DATETIME,
                distance REAL,
                duration REAL
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_route(self, route: Route):
        """Add a route to the system"""
        self.routes[route.route_id] = route
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stops_json = json.dumps([s.to_dict() for s in route.stops])
        cursor.execute('''
            INSERT OR REPLACE INTO routes (route_id, name, stops_json, total_distance)
            VALUES (?, ?, ?, ?)
        ''', (route.route_id, route.name, stops_json, route.total_distance))
        
        conn.commit()
        conn.close()
    
    def add_bus(self, bus: Bus):
        """Add a bus to the system"""
        self.buses[bus.bus_id] = bus
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO buses 
            (bus_id, route_id, current_lat, current_lon, status, passengers, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (bus.bus_id, bus.route.route_id, bus.current_location.lat,
              bus.current_location.lon, bus.status, bus.passengers_on_board,
              datetime.now()))
        
        conn.commit()
        conn.close()
    
    def update_bus_location(self, bus_id: str, location: GPSLocation):
        """Update bus location in real-time"""
        if bus_id in self.buses:
            bus = self.buses[bus_id]
            bus.update_location(location)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE buses 
                SET current_lat = ?, current_lon = ?, timestamp = ?
                WHERE bus_id = ?
            ''', (location.lat, location.lon, datetime.now(), bus_id))
            
            conn.commit()
            conn.close()
    
    def get_bus_status(self, bus_id: str) -> Dict:
        """Get current status of a bus"""
        if bus_id in self.buses:
            bus = self.buses[bus_id]
            
            # Get ETA for next stop
            if bus.current_stop_index < len(bus.route.stops) - 1:
                next_stop = bus.route.stops[bus.current_stop_index + 1]
                eta, confidence = self.eta_predictor.predict_eta(
                    bus.current_location, next_stop
                )
            else:
                eta, confidence = None, 0
            
            return {
                'bus_id': bus_id,
                'route_id': bus.route.route_id,
                'current_location': bus.current_location.to_dict(),
                'current_stop_index': bus.current_stop_index,
                'total_stops': len(bus.route.stops),
                'passengers': bus.passengers_on_board,
                'capacity': bus.capacity,
                'status': bus.status,
                'eta_next_stop': eta.isoformat() if eta else None,
                'eta_confidence': confidence,
                'speed': bus.speed
            }
        return None
    
    def get_all_buses_status(self) -> List[Dict]:
        """Get status of all buses"""
        return [self.get_bus_status(bus_id) for bus_id in self.buses]
    
    def optimize_route(self, route_id: str) -> Tuple[List[int], float]:
        """Optimize a route"""
        if route_id in self.routes:
            route = self.routes[route_id]
            optimized_path, distance = self.optimizer.optimize_with_constraints(
                route.stops
            )
            return optimized_path, distance
        return None, None
    
    def simulate_trip(self, bus_id: str, duration_minutes: int = 60) -> Dict:
        """Simulate a trip for a bus"""
        if bus_id not in self.buses:
            return None
        
        bus = self.buses[bus_id]
        start_time = datetime.now()
        end_time = start_time + timedelta(minutes=duration_minutes)
        
        # Simulate movement
        total_distance = 0
        current_time = start_time
        
        while current_time < end_time and bus.current_stop_index < len(bus.route.stops) - 1:
            # Move to next stop
            next_stop = bus.route.stops[bus.current_stop_index + 1]
            distance = bus.current_location.distance_to(next_stop)
            total_distance += distance
            
            # Simulate travel time (assume 25 km/h average)
            travel_time = (distance / 25) * 60  # in minutes
            
            current_time += timedelta(minutes=travel_time + 2)  # 2 min stop time
            bus.move_to_next_stop()
        
        return {
            'bus_id': bus_id,
            'start_time': start_time.isoformat(),
            'end_time': current_time.isoformat(),
            'total_distance': total_distance,
            'duration': (current_time - start_time).total_seconds() / 60,
            'average_speed': total_distance / ((current_time - start_time).total_seconds() / 3600)
            if (current_time - start_time).total_seconds() > 0 else 0
        }


# Example usage and testing
if __name__ == "__main__":
    import tempfile
    
    # Create sample routes
    route1_stops = [
        GPSLocation(12.9716, 77.5946),  # Main Gate
        GPSLocation(12.9720, 77.5950),  # Library
        GPSLocation(12.9725, 77.5955),  # Auditorium
        GPSLocation(12.9730, 77.5960),  # Cafeteria
        GPSLocation(12.9735, 77.5965),  # Sports Complex
    ]
    
    route1 = Route("R001", "Main Campus Route", route1_stops)
    
    # Create system with temporary database
    db_file = tempfile.NamedTemporaryFile(suffix='.db', delete=False).name
    system = BusTrackingSystem(db_path=db_file)
    system.add_route(route1)
    
    # Add buses
    bus1 = Bus("B001", route1)
    bus2 = Bus("B002", route1)
    system.add_bus(bus1)
    system.add_bus(bus2)
    
    # Add historical data for ETA prediction
    for i in range(20):
        system.eta_predictor.add_historical_trip(
            distance=random.uniform(5, 15),
            time_taken=random.uniform(15, 40),
            hour_of_day=random.randint(7, 18),
            day_of_week=random.randint(0, 6)
        )
    
    # Test optimization
    optimized_path, distance = system.optimize_route("R001")
    print(f"Optimized path: {optimized_path}")
    print(f"Total distance: {distance:.2f} km")
    
    # Test ETA prediction
    eta, confidence = system.eta_predictor.predict_eta(
        route1_stops[0], route1_stops[-1]
    )
    print(f"ETA: {eta}, Confidence: {confidence:.2f}")
    
    # Simulate trip
    trip_result = system.simulate_trip("B001", 60)
    print(f"Trip simulation: {trip_result}")
