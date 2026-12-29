"""Compare expected index definitions and unique keys without writing to Atlas."""
from app.config.database import init_indexes

class Plan:
    def __init__(self):
        self.entries = []
    def __getitem__(self, collection):
        self.collection = collection
        return self
    def create_index(self, keys, name, unique=False):
        self.entries.append((self.collection, keys, name, unique))

def inspect_indexes(db):
    plan = Plan()
    init_indexes(plan)
    existing = set(db.list_collection_names())
    issues = []
    for collection, keys, name, unique in plan.entries:
        if collection not in existing:
            continue
        coll = db[collection]
        for idx_name, spec in coll.index_information().items():
            same_key = list(spec['key']) == keys
            if idx_name != name and not same_key:
                continue
            if (idx_name != name or not same_key or bool(spec.get('unique')) != unique
                    or spec.get('sparse') or 'partialFilterExpression' in spec or 'collation' in spec):
                issues.append(f"{collection}: review existing index for {name}")
        if unique:
            group = {field: {"$ifNull": ["$"+field, None]} for field,_ in keys}
            pipeline = [{"$group":{"_id":group,"n":{"$sum":1}}},
                        {"$match":{"n":{"$gt":1}}},{"$limit":1},{"$project":{"_id":0,"n":1}}]
            if next(iter(coll.aggregate(pipeline)), None):
                issues.append(f"{collection}: duplicate values for {name}")
    return issues
