"""
Flask API Server for Bus Tracking System
Provides REST endpoints for frontend applications
"""

from flask import Flask, jsonify, request
from datetime import datetime, timedelta
import json
from bus_tracking_system import (
    BusTrackingSystem, Bus, Route, GPSLocation, 
    RouteOptimizer, ETAPredictor, TrafficSimulator
)

app = Flask(__name__)

# Initialize system
system = BusTrackingSystem()

# Sample data initialization
def initialize_sample_data():
    """Initialize system with sample routes and buses"""
    
    # Route 1: Main Campus Loop
    route1_stops = [
        GPSLocation(12.9716, 77.5946),  # Main Gate
        GPSLocation(12.9720, 77.5950),  # Library
        GPSLocation(12.9725, 77.5955),  # Auditorium
        GPSLocation(12.9730, 77.5960),  # Cafeteria
        GPSLocation(12.9735, 77.5965),  # Sports Complex
        GPSLocation(12.9716, 77.5946),  # Back to Main Gate
    ]
    route1 = Route("R001", "Main Campus Loop", route1_stops)
    system.add_route(route1)
    
    # Route 2: Hostel Route
    route2_stops = [
        GPSLocation(12.9716, 77.5946),  # Main Gate
        GPSLocation(12.9740, 77.5970),  # Boys Hostel
        GPSLocation(12.9745, 77.5975),  # Girls Hostel
        GPSLocation(12.9750, 77.5980),  # Medical Center
        GPSLocation(12.9716, 77.5946),  # Back to Main Gate
    ]
    route2 = Route("R002", "Hostel Route", route2_stops)
    system.add_route(route2)
    
    # Add buses
    bus1 = Bus("B001", route1, capacity=50)
    bus2 = Bus("B002", route1, capacity=50)
    bus3 = Bus("B003", route2, capacity=40)
    
    system.add_bus(bus1)
    system.add_bus(bus2)
    system.add_bus(bus3)
    
    # Add historical ETA data
    import random
    for i in range(50):
        system.eta_predictor.add_historical_trip(
            distance=random.uniform(3, 12),
            time_taken=random.uniform(10, 35),
            hour_of_day=random.randint(7, 18),
            day_of_week=random.randint(0, 6)
        )


# API Routes

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'buses_active': len(system.buses),
        'routes_available': len(system.routes)
    })


@app.route('/api/buses', methods=['GET'])
def get_all_buses():
    """Get all buses with current status"""
    buses_status = system.get_all_buses_status()
    return jsonify({
        'status': 'success',
        'data': buses_status,
        'count': len(buses_status),
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/buses/<bus_id>', methods=['GET'])
def get_bus_status(bus_id):
    """Get status of a specific bus"""
    bus_status = system.get_bus_status(bus_id)
    
    if bus_status:
        return jsonify({
            'status': 'success',
            'data': bus_status,
            'timestamp': datetime.now().isoformat()
        })
    else:
        return jsonify({
            'status': 'error',
            'message': f'Bus {bus_id} not found'
        }), 404


@app.route('/api/buses/<bus_id>/location', methods=['POST'])
def update_bus_location(bus_id):
    """Update bus location (real-time tracking)"""
    data = request.get_json()
    
    try:
        location = GPSLocation(data['latitude'], data['longitude'])
        system.update_bus_location(bus_id, location)
        
        return jsonify({
            'status': 'success',
            'message': f'Location updated for bus {bus_id}',
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400


@app.route('/api/routes', methods=['GET'])
def get_all_routes():
    """Get all available routes"""
    routes_data = [route.to_dict() for route in system.routes.values()]
    
    return jsonify({
        'status': 'success',
        'data': routes_data,
        'count': len(routes_data),
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/routes/<route_id>', methods=['GET'])
def get_route(route_id):
    """Get specific route details"""
    if route_id in system.routes:
        route = system.routes[route_id]
        return jsonify({
            'status': 'success',
            'data': route.to_dict(),
            'timestamp': datetime.now().isoformat()
        })
    else:
        return jsonify({
            'status': 'error',
            'message': f'Route {route_id} not found'
        }), 404


@app.route('/api/routes/<route_id>/optimize', methods=['GET'])
def optimize_route(route_id):
    """Optimize a route"""
    optimized_path, distance = system.optimize_route(route_id)
    
    if optimized_path:
        return jsonify({
            'status': 'success',
            'route_id': route_id,
            'optimized_path': optimized_path,
            'total_distance': distance,
            'timestamp': datetime.now().isoformat()
        })
    else:
        return jsonify({
            'status': 'error',
            'message': f'Route {route_id} not found'
        }), 404


@app.route('/api/eta/bus/<bus_id>', methods=['GET'])
def get_bus_eta(bus_id):
    """Get ETA for all remaining stops for a bus"""
    if bus_id not in system.buses:
        return jsonify({
            'status': 'error',
            'message': f'Bus {bus_id} not found'
        }), 404
    
    bus = system.buses[bus_id]
    etas = system.eta_predictor.predict_eta_for_route(bus)
    
    # Convert to JSON-serializable format
    etas_json = {}
    for stop_idx, (eta_time, confidence) in etas.items():
        etas_json[str(stop_idx)] = {
            'eta': eta_time.isoformat(),
            'confidence': confidence,
            'stop_name': f'Stop {stop_idx}'
        }
    
    return jsonify({
        'status': 'success',
        'bus_id': bus_id,
        'current_stop': bus.current_stop_index,
        'etas': etas_json,
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/eta/predict', methods=['POST'])
def predict_eta():
    """Predict ETA between two locations"""
    data = request.get_json()
    
    try:
        from_location = GPSLocation(data['from_lat'], data['from_lon'])
        to_location = GPSLocation(data['to_lat'], data['to_lon'])
        
        eta, confidence = system.eta_predictor.predict_eta(from_location, to_location)
        
        return jsonify({
            'status': 'success',
            'from': from_location.to_dict(),
            'to': to_location.to_dict(),
            'eta': eta.isoformat(),
            'confidence': confidence,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400


@app.route('/api/traffic/congestion', methods=['GET'])
def get_traffic_congestion():
    """Get current traffic congestion level"""
    now = datetime.now()
    congestion = system.traffic_simulator.set_congestion(now.hour, now.weekday())
    
    return jsonify({
        'status': 'success',
        'congestion_level': congestion,
        'hour': now.hour,
        'day_of_week': now.weekday(),
        'timestamp': now.isoformat()
    })


@app.route('/api/traffic/incident', methods=['POST'])
def report_traffic_incident():
    """Report a traffic incident"""
    data = request.get_json()
    
    try:
        location = GPSLocation(data['latitude'], data['longitude'])
        system.traffic_simulator.add_incident(
            location=location,
            severity=data.get('severity', 0.5),
            duration_minutes=data.get('duration', 30)
        )
        
        return jsonify({
            'status': 'success',
            'message': 'Incident reported',
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400


@app.route('/api/simulation/trip', methods=['POST'])
def simulate_trip():
    """Simulate a trip for a bus"""
    data = request.get_json()
    bus_id = data.get('bus_id')
    duration = data.get('duration_minutes', 60)
    
    if bus_id not in system.buses:
        return jsonify({
            'status': 'error',
            'message': f'Bus {bus_id} not found'
        }), 404
    
    trip_result = system.simulate_trip(bus_id, duration)
    
    return jsonify({
        'status': 'success',
        'data': trip_result,
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/analytics/fleet', methods=['GET'])
def get_fleet_analytics():
    """Get fleet analytics and statistics"""
    buses_status = system.get_all_buses_status()
    
    total_passengers = sum(b['passengers'] for b in buses_status)
    total_capacity = sum(b['capacity'] for b in buses_status)
    utilization = (total_passengers / total_capacity * 100) if total_capacity > 0 else 0
    
    active_buses = sum(1 for b in buses_status if b['status'] == 'in_transit')
    
    return jsonify({
        'status': 'success',
        'data': {
            'total_buses': len(buses_status),
            'active_buses': active_buses,
            'total_passengers': total_passengers,
            'total_capacity': total_capacity,
            'utilization_percentage': utilization,
            'routes_active': len(system.routes)
        },
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/analytics/route/<route_id>', methods=['GET'])
def get_route_analytics(route_id):
    """Get analytics for a specific route"""
    if route_id not in system.routes:
        return jsonify({
            'status': 'error',
            'message': f'Route {route_id} not found'
        }), 404
    
    route = system.routes[route_id]
    buses_on_route = [b for b in system.buses.values() if b.route.route_id == route_id]
    
    return jsonify({
        'status': 'success',
        'data': {
            'route_id': route_id,
            'route_name': route.name,
            'total_distance': route.total_distance,
            'number_of_stops': len(route.stops),
            'buses_on_route': len(buses_on_route),
            'total_passengers': sum(b.passengers_on_board for b in buses_on_route),
            'average_speed': 25  # km/h
        },
        'timestamp': datetime.now().isoformat()
    })


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({
        'status': 'error',
        'message': 'Endpoint not found'
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({
        'status': 'error',
        'message': 'Internal server error'
    }), 500


if __name__ == '__main__':
    initialize_sample_data()
    app.run(debug=True, host='0.0.0.0', port=5000)
