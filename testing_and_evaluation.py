"""
Testing and Performance Evaluation Module
Comprehensive testing suite for the Bus Tracking System
"""

import random
import time
import json
from datetime import datetime, timedelta
from typing import List, Dict, Tuple
import numpy as np
from bus_tracking_system import (
    BusTrackingSystem, Bus, Route, GPSLocation,
    RouteOptimizer, ETAPredictor, TrafficSimulator
)


class PerformanceTester:
    """Tests system performance and generates metrics"""
    
    def __init__(self):
        self.test_results = {}
        self.performance_metrics = {}
    
    def test_route_optimization(self, num_stops: int = 10, 
                               num_iterations: int = 100) -> Dict:
        """Test route optimization performance"""
        print(f"\n--- Testing Route Optimization ({num_stops} stops, {num_iterations} iterations) ---")
        
        times = []
        distances = []
        
        for i in range(num_iterations):
            # Generate random stops
            stops = [
                GPSLocation(
                    12.9716 + random.uniform(-0.01, 0.01),
                    77.5946 + random.uniform(-0.01, 0.01)
                )
                for _ in range(num_stops)
            ]
            
            # Measure optimization time
            start_time = time.time()
            optimizer = RouteOptimizer()
            path, distance = optimizer.optimize_with_constraints(stops)
            elapsed = time.time() - start_time
            
            times.append(elapsed)
            distances.append(distance)
        
        result = {
            'num_stops': num_stops,
            'num_iterations': num_iterations,
            'avg_time_ms': np.mean(times) * 1000,
            'min_time_ms': np.min(times) * 1000,
            'max_time_ms': np.max(times) * 1000,
            'std_time_ms': np.std(times) * 1000,
            'avg_distance_km': np.mean(distances),
            'min_distance_km': np.min(distances),
            'max_distance_km': np.max(distances),
        }
        
        print(f"Average optimization time: {result['avg_time_ms']:.2f} ms")
        print(f"Average route distance: {result['avg_distance_km']:.2f} km")
        
        return result
    
    def test_eta_prediction(self, num_predictions: int = 100) -> Dict:
        """Test ETA prediction accuracy"""
        print(f"\n--- Testing ETA Prediction ({num_predictions} predictions) ---")
        
        predictor = ETAPredictor()
        
        # Add historical data
        for i in range(200):
            predictor.add_historical_trip(
                distance=random.uniform(2, 15),
                time_taken=random.uniform(10, 50),
                hour_of_day=random.randint(7, 18),
                day_of_week=random.randint(0, 6)
            )
        
        # Make predictions
        predictions = []
        actual_times = []
        errors = []
        
        for i in range(num_predictions):
            from_loc = GPSLocation(
                12.9716 + random.uniform(-0.01, 0.01),
                77.5946 + random.uniform(-0.01, 0.01)
            )
            to_loc = GPSLocation(
                12.9716 + random.uniform(-0.01, 0.01),
                77.5946 + random.uniform(-0.01, 0.01)
            )
            
            distance = from_loc.distance_to(to_loc)
            
            # Predict ETA
            eta, confidence = predictor.predict_eta(from_loc, to_loc)
            
            # Simulate actual time (with some variance)
            actual_time = (distance / 25) * 60 + random.uniform(-5, 5)
            
            # Calculate error
            predicted_time = (eta - datetime.now()).total_seconds() / 60
            error = abs(predicted_time - actual_time)
            
            predictions.append(predicted_time)
            actual_times.append(actual_time)
            errors.append(error)
        
        result = {
            'num_predictions': num_predictions,
            'avg_error_minutes': np.mean(errors),
            'min_error_minutes': np.min(errors),
            'max_error_minutes': np.max(errors),
            'std_error_minutes': np.std(errors),
            'accuracy_percentage': 100 - (np.mean(errors) / np.mean(actual_times) * 100),
            'avg_confidence': np.mean([c for _, c in 
                                      [predictor.predict_eta(
                                          GPSLocation(12.9716, 77.5946),
                                          GPSLocation(12.9720, 77.5950)
                                      ) for _ in range(10)]])
        }
        
        print(f"Average prediction error: {result['avg_error_minutes']:.2f} minutes")
        print(f"Accuracy: {result['accuracy_percentage']:.2f}%")
        
        return result
    
    def test_real_time_tracking(self, num_buses: int = 5, 
                               num_updates: int = 100) -> Dict:
        """Test real-time tracking performance"""
        print(f"\n--- Testing Real-Time Tracking ({num_buses} buses, {num_updates} updates) ---")
        
        import tempfile
        db_file = tempfile.NamedTemporaryFile(suffix='.db', delete=False).name
        system = BusTrackingSystem(db_path=db_file)
        
        # Create route
        route_stops = [
            GPSLocation(12.9716 + i*0.001, 77.5946 + i*0.001)
            for i in range(10)
        ]
        route = Route("R001", "Test Route", route_stops)
        system.add_route(route)
        
        # Add buses
        buses = []
        for i in range(num_buses):
            bus = Bus(f"B{i:03d}", route)
            system.add_bus(bus)
            buses.append(bus)
        
        # Measure update performance
        update_times = []
        
        for update_num in range(num_updates):
            start_time = time.time()
            
            # Update all buses
            for bus in buses:
                new_lat = 12.9716 + random.uniform(-0.01, 0.01)
                new_lon = 77.5946 + random.uniform(-0.01, 0.01)
                location = GPSLocation(new_lat, new_lon)
                system.update_bus_location(bus.bus_id, location)
            
            # Get all bus statuses
            statuses = system.get_all_buses_status()
            
            elapsed = time.time() - start_time
            update_times.append(elapsed)
        
        result = {
            'num_buses': num_buses,
            'num_updates': num_updates,
            'avg_update_time_ms': np.mean(update_times) * 1000,
            'min_update_time_ms': np.min(update_times) * 1000,
            'max_update_time_ms': np.max(update_times) * 1000,
            'updates_per_second': 1 / np.mean(update_times),
            'total_time_seconds': sum(update_times)
        }
        
        print(f"Average update time: {result['avg_update_time_ms']:.2f} ms")
        print(f"Updates per second: {result['updates_per_second']:.2f}")
        
        return result
    
    def test_scalability(self, max_buses: int = 50, 
                        step: int = 5) -> Dict:
        """Test system scalability with increasing number of buses"""
        print(f"\n--- Testing Scalability (up to {max_buses} buses) ---")
        
        import tempfile
        scalability_results = {}
        
        for num_buses in range(step, max_buses + 1, step):
            db_file = tempfile.NamedTemporaryFile(suffix='.db', delete=False).name
            system = BusTrackingSystem(db_path=db_file)
            
            # Create route
            route_stops = [
                GPSLocation(12.9716 + i*0.001, 77.5946 + i*0.001)
                for i in range(10)
            ]
            route = Route("R001", "Test Route", route_stops)
            system.add_route(route)
            
            # Add buses
            for i in range(num_buses):
                bus = Bus(f"B{i:03d}", route)
                system.add_bus(bus)
            
            # Measure performance
            start_time = time.time()
            
            for i in range(10):
                statuses = system.get_all_buses_status()
            
            elapsed = time.time() - start_time
            avg_time = elapsed / 10
            
            scalability_results[num_buses] = {
                'avg_time_ms': avg_time * 1000,
                'throughput': 10 / elapsed
            }
            
            print(f"Buses: {num_buses}, Avg time: {avg_time*1000:.2f} ms")
        
        return scalability_results
    
    def test_traffic_simulation(self, num_scenarios: int = 20) -> Dict:
        """Test traffic simulation and delay calculation"""
        print(f"\n--- Testing Traffic Simulation ({num_scenarios} scenarios) ---")
        
        simulator = TrafficSimulator()
        delay_factors = []
        congestion_levels = []
        
        for scenario in range(num_scenarios):
            hour = random.randint(0, 23)
            day = random.randint(0, 6)
            
            congestion = simulator.set_congestion(hour, day)
            congestion_levels.append(congestion)
            
            # Test delay factor
            location = GPSLocation(
                12.9716 + random.uniform(-0.01, 0.01),
                77.5946 + random.uniform(-0.01, 0.01)
            )
            delay = simulator.get_delay_factor(location)
            delay_factors.append(delay)
        
        result = {
            'num_scenarios': num_scenarios,
            'avg_congestion_level': np.mean(congestion_levels),
            'avg_delay_factor': np.mean(delay_factors),
            'min_delay_factor': np.min(delay_factors),
            'max_delay_factor': np.max(delay_factors),
            'peak_hour_congestion': simulator.set_congestion(8, 2),  # 8 AM on Wednesday
            'off_peak_congestion': simulator.set_congestion(14, 2),  # 2 PM on Wednesday
        }
        
        print(f"Average congestion level: {result['avg_congestion_level']:.2f}")
        print(f"Average delay factor: {result['avg_delay_factor']:.2f}")
        
        return result
    
    def test_database_operations(self, num_operations: int = 1000) -> Dict:
        """Test database performance"""
        print(f"\n--- Testing Database Operations ({num_operations} operations) ---")
        
        import tempfile
        db_file = tempfile.NamedTemporaryFile(suffix='.db', delete=False).name
        system = BusTrackingSystem(db_path=db_file)
        
        # Create test data
        route_stops = [
            GPSLocation(12.9716 + i*0.001, 77.5946 + i*0.001)
            for i in range(10)
        ]
        route = Route("R001", "Test Route", route_stops)
        system.add_route(route)
        
        # Add buses
        for i in range(10):
            bus = Bus(f"B{i:03d}", route)
            system.add_bus(bus)
        
        # Measure database operations
        operation_times = []
        
        for i in range(num_operations):
            start_time = time.time()
            
            bus_id = f"B{random.randint(0, 9):03d}"
            new_location = GPSLocation(
                12.9716 + random.uniform(-0.01, 0.01),
                77.5946 + random.uniform(-0.01, 0.01)
            )
            system.update_bus_location(bus_id, new_location)
            
            elapsed = time.time() - start_time
            operation_times.append(elapsed)
        
        result = {
            'num_operations': num_operations,
            'avg_operation_time_ms': np.mean(operation_times) * 1000,
            'min_operation_time_ms': np.min(operation_times) * 1000,
            'max_operation_time_ms': np.max(operation_times) * 1000,
            'operations_per_second': 1 / np.mean(operation_times),
            'total_time_seconds': sum(operation_times)
        }
        
        print(f"Average operation time: {result['avg_operation_time_ms']:.2f} ms")
        print(f"Operations per second: {result['operations_per_second']:.2f}")
        
        return result


class SystemTester:
    """Comprehensive system testing"""
    
    def __init__(self):
        self.test_results = {}
    
    def run_all_tests(self) -> Dict:
        """Run all tests"""
        print("\n" + "="*60)
        print("COMPREHENSIVE SYSTEM TESTING")
        print("="*60)
        
        tester = PerformanceTester()
        
        # Run all tests
        self.test_results['route_optimization'] = tester.test_route_optimization(
            num_stops=10, num_iterations=50
        )
        
        self.test_results['eta_prediction'] = tester.test_eta_prediction(
            num_predictions=100
        )
        
        self.test_results['real_time_tracking'] = tester.test_real_time_tracking(
            num_buses=5, num_updates=50
        )
        
        self.test_results['scalability'] = tester.test_scalability(
            max_buses=30, step=5
        )
        
        self.test_results['traffic_simulation'] = tester.test_traffic_simulation(
            num_scenarios=20
        )
        
        self.test_results['database_operations'] = tester.test_database_operations(
            num_operations=500
        )
        
        return self.test_results
    
    def generate_test_report(self) -> str:
        """Generate a text report of test results"""
        report = "\n" + "="*60 + "\n"
        report += "SYSTEM TEST REPORT\n"
        report += "="*60 + "\n"
        report += f"Generated: {datetime.now().isoformat()}\n\n"
        
        for test_name, results in self.test_results.items():
            report += f"\n{test_name.upper()}\n"
            report += "-" * 40 + "\n"
            
            if isinstance(results, dict):
                for key, value in results.items():
                    if isinstance(value, float):
                        report += f"{key}: {value:.2f}\n"
                    else:
                        report += f"{key}: {value}\n"
            
            report += "\n"
        
        return report
    
    def save_results_to_json(self, filename: str):
        """Save test results to JSON file"""
        # Convert numpy types to native Python types
        def convert_to_serializable(obj):
            if isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, np.floating):
                return float(obj)
            elif isinstance(obj, dict):
                return {k: convert_to_serializable(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_to_serializable(item) for item in obj]
            return obj
        
        serializable_results = convert_to_serializable(self.test_results)
        
        with open(filename, 'w') as f:
            json.dump(serializable_results, f, indent=2)
        
        print(f"\nTest results saved to {filename}")


if __name__ == "__main__":
    # Run comprehensive tests
    tester = SystemTester()
    results = tester.run_all_tests()
    
    # Generate and print report
    report = tester.generate_test_report()
    print(report)
    
    # Save results
    tester.save_results_to_json('test_results.json')
