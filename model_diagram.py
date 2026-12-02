"""Dependency-free feature-model diagram data, layout and Tk canvas viewer."""
from collections import deque
import tkinter as tk
from tkinter import ttk


def diagram_data(fm, root, selected=None):
    visible = set(fm.features) if selected is None else set(selected) & set(fm.features)
    nodes = {('feature', name): {'label': name, 'kind': 'feature'} for name in sorted(visible)}
    edges = []
    for relation in ('mandatory', 'optional', 'xor', 'or'):
        for parent, raw_children in sorted(fm.structural.get(relation, {}).items()):
            children = sorted(set(raw_children) & visible)
            if parent not in visible or not children:
                continue
            source = ('feature', parent)
            if relation in ('xor', 'or'):
                group = ('group', relation, parent)
                nodes[group] = {'label': 'XOR: 1' if relation == 'xor' else 'OR: 1+', 'kind': 'group'}
                edges.append((source, group, 'group'))
                source = group
            for child in children:
                edges.append((source, ('feature', child), relation))
    for relation in ('requires', 'excludes'):
        seen = set()
        for source, targets in sorted(fm.cross_tree.get(relation, {}).items()):
            for target in sorted(set(targets)):
                if source not in visible or target not in visible:
                    continue
                pair = frozenset((source, target))
                if relation == 'excludes' and pair in seen:
                    continue
                seen.add(pair)
                edges.append((('feature', source), ('feature', target), relation))
    return nodes, edges


def diagram_layout(nodes, edges, root):
    adjacency = {node: [] for node in nodes}
    for source, target, relation in edges:
        if relation not in ('requires', 'excludes'):
            adjacency[source].append(target)
    depth = {}
    tree_children = {node: [] for node in nodes}
    incoming = {target for source in adjacency for target in adjacency[source]}
    starts = [('feature', root)] + sorted(set(nodes) - incoming)
    forest = []
    # Disconnected components and malformed structural cycles remain visible.
    for start in starts + sorted(nodes):
        if start not in nodes or start in depth:
            continue
        forest.append(start)
        depth[start] = 0
        queue = deque([start])
        while queue:
            source = queue.popleft()
            for target in sorted(adjacency[source]):
                if target not in depth:
                    depth[target] = depth[source] + 1
                    tree_children[source].append(target)
                    queue.append(target)
    # Place each structural subtree together; center parents above children.
    # Iterative postorder avoids recursion limits on deep synthetic models.
    positions = {}
    leaf_index = 0
    for start in forest:
        stack = [(start, False)]
        while stack:
            node, ready = stack.pop()
            if not ready and tree_children[node]:
                stack.append((node, True))
                stack.extend((child, False) for child in reversed(tree_children[node]))
                continue
            if tree_children[node]:
                x = sum(positions[child][0] for child in tree_children[node]) / len(tree_children[node])
            else:
                x = 150 + leaf_index * 260
                leaf_index += 1
            positions[node] = (x, 80 + depth[node] * 140)
    return positions


def compact_cross_routes(nodes, edges, positions, routes):
    """Prefer short clear straight/L/Z links; retain outside routes as fallback."""
    from bisect import bisect_left, insort

    boxes = []
    buckets = {}
    for key, (x, y) in positions.items():
        if key[0] == 'feature':
            rect = (x-112, y-23, x+112, y+23)
        else:
            rect = (x-60, y-25, x+60, y+25)
        boxes.append((key, rect))
    # Cardinality circles are obstacles too.
    for source, target, relation in edges:
        if relation in ('mandatory', 'optional'):
            x, y = positions[target]
            boxes.append((('marker', target), (x-9, y-39, x+9, y-21)))
    for index, (_, (x0,y0,x1,y1)) in enumerate(boxes):
        for bx in range(int((x0-4)//260), int((x1+4)//260)+1):
            for by in range(int((y0-4)//128), int((y1+4)//128)+1):
                buckets.setdefault((bx,by), []).append(index)
    tracks = {'h': {}, 'v': {}}
    track_coordinates = {'h': [], 'v': []}
    large_view = sum(edge[2] in ('requires','excludes') for edge in edges) > 300

    def segments(points):
        for (x0,y0),(x1,y1) in zip(points,points[1:]):
            if x0==x1 and y0==y1:
                continue
            yield ('h',y0,min(x0,x1),max(x0,x1)) if y0==y1 else ('v',x0,min(y0,y1),max(y0,y1))

    def simplify(points):
        result=[]
        for point in points:
            if result and point==result[-1]:
                continue
            while len(result)>1 and ((result[-2][0]==result[-1][0]==point[0])
                                     or (result[-2][1]==result[-1][1]==point[1])):
                result.pop()
            result.append(point)
        return tuple(result)

    def clear(points, endpoints):
        if len(points)<2:
            return False
        def outward(point, neighbour, key):
            x,y=positions[key]
            if point[0]==x-112:return neighbour[0]<point[0]
            if point[0]==x+112:return neighbour[0]>point[0]
            if point[1]==y-23:return neighbour[1]<point[1]
            if point[1]==y+23:return neighbour[1]>point[1]
            return False
        if not outward(points[0],points[1],endpoints[0]):return False
        if not outward(points[-1],points[-2],endpoints[1]):return False
        for direction, coordinate, low, high in segments(points):
            coordinates=track_coordinates[direction]
            ci=bisect_left(coordinates,coordinate-16)
            while ci<len(coordinates) and coordinates[ci]<=coordinate+16:
                intervals=tracks[direction][coordinates[ci]]
                at=bisect_left(intervals, (low, float('-inf')))
                if at and intervals[at-1][1]>low+1:
                    return False
                if at<len(intervals) and intervals[at][0]<high-1:
                    return False
                ci+=1
            if direction=='h':
                x0,x1,y0,y1=low,high,coordinate,coordinate
            else:
                x0,x1,y0,y1=coordinate,coordinate,low,high
            checked=set()
            for bx in range(int(x0//260),int(x1//260)+1):
                for by in range(int(y0//128),int(y1//128)+1):
                    for index in buckets.get((bx,by), ()):
                        if index in checked:
                            continue
                        checked.add(index)
                        key,(a,b,c,d)=boxes[index]
                        padding=0 if key in endpoints else 4
                        a,b,c,d=a-padding,b-padding,c+padding,d+padding
                        if direction=='h':
                            hit=b<coordinate<d and max(low,a)<min(high,c)
                        else:
                            hit=a<coordinate<c and max(low,b)<min(high,d)
                        if hit:
                            return False
        return True

    def anchors(key):
        x,y=positions[key]
        return ((x-112,y-12),(x-112,y+12),(x+112,y-12),(x+112,y+12),
                (x-75,y-23),(x+75,y-23),(x-85,y+23),(x+85,y+23))

    def score(points):
        length=sum(abs(a-c)+abs(b-d) for (a,b),(c,d) in zip(points,points[1:]))
        return length+8*max(0,len(points)-2),len(points),points

    def clean_requires_path(source,target):
        sx,sy=positions[source];tx,ty=positions[target]
        offsets=(-90,-66,-42,42,66,90)
        if abs(sy-ty)<1:
            starts=[(sx+offset,sy-23) for offset in offsets]
            ends=[(tx+offset,ty-23) for offset in offsets]
            rows=[min(sy,ty)-71-i*24 for i in range(24)]
        elif sy<ty:
            starts=[(sx+offset,sy+23) for offset in offsets]
            ends=[(tx+offset,ty-23) for offset in offsets]
            mid=(sy+ty)/2
            rows=[mid+i*24 for i in (0,-1,1,-2,2,-3,3) if sy+47<mid+i*24<ty-47]
        else:
            starts=[(sx+offset,sy-23) for offset in offsets]
            ends=[(tx+offset,ty+23) for offset in offsets]
            mid=(sy+ty)/2
            rows=[mid+i*24 for i in (0,-1,1,-2,2,-3,3) if ty+47<mid+i*24<sy-47]
        choices=set()
        for start in starts:
            for end in ends:
                for row in rows:
                    if row<12:continue
                    points=simplify((start,(start[0],row),(end[0],row),end))
                    choices.add(points)
        for points in sorted(choices,key=score):
            if clear(points,(source,target)):
                return points
        return None

    def short_path(source,target):
        if source==target:
            return None
        pairs=[(a,b) for a in anchors(source) for b in anchors(target)]
        if large_view:
            # Focused views retain the full local search; avoid a long pause
            # when thousands of unrelated links are displayed together.
            pairs=sorted(pairs,key=lambda pair:abs(pair[0][0]-pair[1][0])+abs(pair[0][1]-pair[1][1]))[:16]
        candidates=set()
        for (x0,y0),(x1,y1) in pairs:
            candidates.add(simplify(((x0,y0),(x1,y0),(x1,y1))))
            candidates.add(simplify(((x0,y0),(x0,y1),(x1,y1))))
        for points in sorted(candidates,key=score):
            if clear(points,(source,target)):
                return points
        if large_view:
            return None
        # Only try additional bends if direct/one-bend routes are blocked.
        candidates=set()
        sx,sy=positions[source];tx,ty=positions[target]
        for (x0,y0),(x1,y1) in pairs:
            for mid in ((x0+x1)/2, (x0+x1)/2-18, (x0+x1)/2+18,
                        sx-132,sx+132,tx-132,tx+132):
                candidates.add(simplify(((x0,y0),(mid,y0),(mid,y1),(x1,y1))))
            for mid in ((y0+y1)/2, (y0+y1)/2-18, (y0+y1)/2+18,
                        sy-48,sy+88,ty-48,ty+88):
                candidates.add(simplify(((x0,y0),(x0,mid),(x1,mid),(x1,y1))))
        for points in sorted(candidates,key=score):
            if clear(points,(source,target)):
                return points
        return None

    cross=[edge for edge in edges if edge[2] in ('requires','excludes')]
    cross.sort(key=lambda e:abs(positions[e[0]][0]-positions[e[1]][0])
               +abs(positions[e[0]][1]-positions[e[1]][1]))
    for edge in cross:
        preferred = clean_requires_path(edge[0],edge[1]) if edge[2]=='requires' and not large_view else None
        routes[edge]=(preferred or routes[edge]) if edge[2]=='requires' else (short_path(edge[0],edge[1]) or routes[edge])
        for direction,coordinate,low,high in segments(routes[edge]):
            if coordinate not in tracks[direction]:
                tracks[direction][coordinate]=[]
                insort(track_coordinates[direction],coordinate)
            insort(tracks[direction][coordinate],(low,high))
    # Remove space reserved for outside lanes that were not actually needed.
    min_x=min([rect[0] for _,rect in boxes]+[x for path in routes.values() for x,y in path],default=0)
    shift=40-min_x
    positions={key:(x+shift,y) for key,(x,y) in positions.items()}
    routes={edge:tuple((x+shift,y) for x,y in points) for edge,points in routes.items()}
    max_x=max([rect[2]+shift for _,rect in boxes]+[x for path in routes.values() for x,y in path]+[300])
    max_y=max([rect[3] for _,rect in boxes]+[y for path in routes.values() for x,y in path]+[200])
    return positions,routes,(max_x+40,max_y+40)


def diagram_routes(nodes, edges, root):
    positions = diagram_layout(nodes, edges, root)

    cross = [
        (index, edge)
        for index, edge in enumerate(edges)
        if edge[2] in ("requires", "excludes")
    ]

    # প্রতিটি endpoint-এর জন্য আলাদা horizontal row।
    endpoints = {}

    for index, (source, target, _) in cross:
        for end, node in enumerate((source, target)):
            token = (index, end)
            level = positions[node][1]
            endpoints.setdefault(level, []).append(token)

    adjusted_y = {}
    row_for = {}
    cursor = 35

    for level in sorted({y for x, y in positions.values()}):
        items = endpoints.get(level, [])

        for row, token in enumerate(items):
            row_for[token] = cursor + 12 + row * 12

        adjusted_y[level] = cursor + max(24, len(items) * 12) + 55
        cursor = adjusted_y[level] + 100

    positions = {
        node: (x, adjusted_y[y])
        for node, (x, y) in positions.items()
    }

    left = min((x for x, y in positions.values()), default=150) - 150
    right = max((x for x, y in positions.values()), default=300) + 150

    counts = {"left": 0, "right": 0}
    plans = {}
    side_ports = {}

    # কাছের দিক এবং সেই দিকের ভিড় বিবেচনা করে route নির্বাচন।
    for index, (source, target, _) in cross:
        x1 = positions[source][0]
        x2 = positions[target][0]

        costs = {
            "left": x1 + x2 - 2 * left + 44 * counts["left"],
            "right": 2 * right - x1 - x2 + 44 * counts["right"],
        }

        side = min(
            counts,
            key=lambda name: (costs[name], counts[name], name)
        )

        plans[index] = (side, counts[side])
        counts[side] += 1

        for end, node in enumerate((source, target)):
            side_ports.setdefault((node, side), []).append((index, end))

    # বাঁ পাশের route যেন canvas-এর বাইরে না যায়।
    shift = 0

    if counts["left"]:
        shift = max(
            0,
            40 - (left - 30 - max(0, counts["left"] - 1) * 22)
        )

    positions = {
        node: (x + shift, y)
        for node, (x, y) in positions.items()
    }

    left += shift
    right += shift

    groups_by_parent = {}
    for node in nodes:
        if node[0] == 'group' and ('feature', node[2]) in positions:
            groups_by_parent.setdefault(node[2], []).append(node)
    for parent, groups in groups_by_parent.items():
        px, py = positions[('feature', parent)]
        for index, group in enumerate(sorted(groups)):
            offset = 0 if len(groups) == 1 else (-55 if index == 0 else 55)
            positions[group] = (px + offset, py + 48)

    port_x = {}

    for (node, side), tokens in side_ports.items():
        sign = -1 if side == "left" else 1

        for order, token in enumerate(tokens):
            offset = 35 + (order + 1) * 65 / (len(tokens) + 1)
            port_x[token] = positions[node][0] + sign * offset

    routes = {}

    for index, edge in enumerate(edges):
        source, target, relation = edge
        x1, y1 = positions[source]
        x2, y2 = positions[target]

        if relation in ("requires", "excludes"):
            side, number = plans[index]

            if side == "left":
                lane = left - 30 - number * 22
            else:
                lane = right + 30 + number * 22

            xs = port_x[(index, 0)]
            xt = port_x[(index, 1)]
            ys = row_for[(index, 0)]
            yt = row_for[(index, 1)]

            routes[edge] = (
                (xs, y1 - 23),
                (xs, ys),
                (lane, ys),
                (lane, yt),
                (xt, yt),
                (xt, y2 - 23),
            )

        else:
            if relation == 'group':
                routes[edge] = ((x2, y1 + 23), (x2, y2 - 25))
                continue
            start = y1 + (
                25 if nodes[source]["kind"] == "group" else 23
            )

            if relation in ("mandatory", "optional"):
                end = y2 - 30
            elif nodes[target]["kind"] == "group":
                end = y2 - 25
            else:
                end = y2 - 23

            routes[edge] = ((x1, start), (x2, end))

    width = right + 70 + max(0, counts["right"] - 1) * 22
    height = max(
        (y for x, y in positions.values()),
        default=200
    ) + 80

    return compact_cross_routes(nodes, edges, positions, routes)


def filter_cross_tree_edges(nodes, edges, invocations, target=None):
    """Keep all structural edges; filter cross-tree links to a target corridor.

    Requires links must be reachable from an invocation and lead to the target.
    Excludes links are symmetric and are included when incident to the target.
    This computes reachability (including dependency cycles), not an exponential
    enumeration of simple paths, and never treats excludes as invocation edges.
    """
    if target is None:
        return list(edges)
    target_key = ('feature', target)
    outgoing = {node: set() for node in nodes}
    incoming = {node: set() for node in nodes}
    for source, destination, relation in edges:
        if relation != 'excludes':
            outgoing[source].add(destination)
            incoming[destination].add(source)

    def reach(starts, graph):
        seen = set(starts) & set(nodes)
        queue = deque(seen)
        while queue:
            for node in graph[queue.popleft()] - seen:
                seen.add(node)
                queue.append(node)
        return seen

    forward = reach({('feature', f) for f in invocations}, outgoing)
    backward = reach({target_key}, incoming)
    return [edge for edge in edges
            if edge[2] not in ('requires', 'excludes')
            or (edge[2] == 'requires' and edge[0] in forward and edge[1] in backward)
            or (edge[2] == 'excludes' and target_key in edge[:2])]


def diagram_changes(fm, root, current, baseline):
    """Net additions relative to the original barebone (not operation history)."""
    nodes,edges = diagram_data(fm,root,current)
    old_nodes,old_edges = diagram_data(fm,root,baseline)
    changed_nodes = set(nodes)-set(old_nodes)
    current_members,baseline_members = {},{}
    for source,target,_ in edges:
        if source[0]=='group':current_members.setdefault(source,set()).add(target)
    for source,target,_ in old_edges:
        if source[0]=='group':baseline_members.setdefault(source,set()).add(target)
    # A surviving group's selected membership can change after XOR replacement.
    for node in nodes:
        if node[0]=='group' and current_members.get(node,set()) != baseline_members.get(node,set()):
            changed_nodes.add(node)
    old_edge_set = set(old_edges)
    changed_edges = {edge for edge in edges if edge not in old_edge_set
                     or edge[0] in changed_nodes or edge[1] in changed_nodes}
    return changed_nodes,changed_edges


class ModelDiagram:
    def __init__(self, parent, fm, root, barebone=None, *, mode=None,
                 baseline=None, current_provider=None,
                 invocation_features=None, invocation_provider=None):
        self.fm,self.root_feature = fm,root
        self.mode = mode or ('whole' if barebone is None else 'barebone')
        self.baseline = set(baseline if baseline is not None else barebone or ())
        self.current_provider = current_provider
        self.invocation_provider = invocation_provider
        self.invocation_features = set(invocation_features if invocation_features is not None else {root})
        self.filter_target = None
        self.selected = None if barebone is None else set(barebone)
        self.scale,self.job,self.poll_job = 1.0,None,None
        self.window = tk.Toplevel(parent)
        self.window.title({'whole':'Feature Model Diagram','barebone':'Barebone',
                           'current':'Active Configuration'}[self.mode])
        self.window.geometry('1250x800')
        self.window.minsize(700,450)
        self.window.rowconfigure(2,weight=1)
        self.window.columnconfigure(0,weight=1)
        toolbar = ttk.Frame(self.window,padding=8)
        toolbar.grid(row=0,column=0,sticky='ew')
        buttons = ttk.Frame(toolbar)
        buttons.pack(fill=tk.X)
        for label,command in (('Zoom +',lambda:self.zoom(1.25)),('Zoom -',lambda:self.zoom(.8)),
                              ('Reset zoom',lambda:self.zoom(reset=True)),('Fit',self.fit)):
            ttk.Button(buttons,text=label,command=command).pack(side=tk.LEFT,padx=(0,4))
        self.status = ttk.Label(buttons)
        self.status.pack(side=tk.LEFT,padx=10)
        filter_row = ttk.Frame(toolbar)
        filter_row.pack(fill=tk.X,pady=(6,0))
        self.show_cross = tk.BooleanVar(master=self.window,value=True)
        ttk.Checkbutton(filter_row,text='Cross-tree links',variable=self.show_cross,
                        command=self.redraw).pack(side=tk.LEFT,padx=(0,8))
        self.feature_filter = ttk.Combobox(filter_row,state='readonly',width=30)
        self.feature_filter.pack(side=tk.LEFT,padx=(0,6))
        ttk.Button(filter_row,text='Apply',command=self.apply_feature_filter).pack(side=tk.LEFT)
        search_row = ttk.Frame(toolbar)
        search_row.pack(fill=tk.X,pady=(6,0))
        self.search = ttk.Entry(search_row,width=30)
        self.search.pack(side=tk.LEFT,padx=(0,6))
        ttk.Button(search_row,text='Find feature',command=self.find).pack(side=tk.LEFT)
        self.search.bind('<Return>',lambda e:self.find())
        self.legend = ttk.Label(self.window,wraplength=1150,padding=8)
        self.legend.grid(row=1,column=0,sticky='ew')
        frame = ttk.Frame(self.window)
        frame.grid(row=2,column=0,sticky='nsew')
        frame.rowconfigure(0,weight=1);frame.columnconfigure(0,weight=1)
        self.canvas = tk.Canvas(frame,background='#fafafa',highlightthickness=0)
        self.canvas.grid(row=0,column=0,sticky='nsew')
        vertical = ttk.Scrollbar(frame,orient=tk.VERTICAL,command=self.canvas.yview)
        horizontal = ttk.Scrollbar(frame,orient=tk.HORIZONTAL,command=self.canvas.xview)
        vertical.grid(row=0,column=1,sticky='ns');horizontal.grid(row=1,column=0,sticky='ew')
        self.canvas.configure(yscrollcommand=vertical.set,xscrollcommand=horizontal.set)
        self.canvas.bind('<ButtonPress-1>',self.pointer_press)
        self.canvas.bind('<B1-Motion>',lambda e:self.canvas.scan_dragto(e.x,e.y,gain=1))
        self.window.protocol('WM_DELETE_WINDOW',self.close)
        self.window.bind('<Destroy>',self.on_destroy,add='+')
        self.refresh_data()
        self.redraw()
        if self.current_provider is not None:
            self.poll_job = self.window.after(500,self.poll_current)

    def refresh_data(self):
        self.active_features = (set(self.current_provider()) if self.current_provider is not None
                                else set(self.selected if self.selected is not None else self.baseline))
        if self.mode=='current':
            self.selected = set(self.active_features)
        self.nodes,self.edges = diagram_data(self.fm,self.root_feature,self.selected)
        self.group_counts = {}
        for node in self.nodes:
            if node[0] == 'group':
                self.group_counts[node[2]] = self.group_counts.get(node[2], 0) + 1
        self.changed_nodes,self.changed_edges = (diagram_changes(
            self.fm,self.root_feature,self.selected or set(),self.baseline)
            if self.mode=='current' else (set(),set()))
        count = sum(n[0]=='feature' for n in self.nodes)
        values = ['All features'] + sorted(n[1] for n in self.nodes if n[0]=='feature')
        pending = self.feature_filter.get()
        self.feature_filter['values'] = values
        self.feature_filter.set(pending if pending in values else 'All features')
        if self.filter_target is not None and ('feature', self.filter_target) not in self.nodes:
            self.filter_target = None
            self.feature_filter.current(0)
        self.status.configure(text=f'{count} features')
        legend = ('Green boxes defines currently active features. Filled circle = mandatory; hollow circle = optional. Filled triangle = XOR; hollow triangle = OR. '
                  '--> = requires; <--> = excludes.')
        if self.mode=='current':
            added = (self.selected or set())-self.baseline
            removed = self.baseline-(self.selected or set())
            legend += f' Red boxes and relationship defines new Adaptation.'
            if removed:
                legend += ' Removed: '+', '.join(sorted(removed)[:12])+(' ...' if len(removed)>12 else '')
        self.legend.configure(text=legend)

    def invocation_roots(self):
        return set(self.invocation_provider()) if self.invocation_provider is not None else set(self.invocation_features)

    def apply_feature_filter(self):
        value = self.feature_filter.get()
        if self.feature_filter.current() == 0:
            self.filter_target = None
        elif ('feature', value) in self.nodes:
            self.filter_target = value
        else:
            self.status.configure(text='Choose a listed feature')
            return
        self.show_cross.set(True)
        self.redraw()

    def poll_current(self):
        self.poll_job = None
        if not self.window.winfo_exists():return
        if set(self.current_provider()) != self.active_features:
            self.refresh_data();self.redraw()
        self.poll_job = self.window.after(500,self.poll_current)

    def cancel_jobs(self):
        for attr in ('job','poll_job'):
            job = getattr(self,attr,None)
            if job is not None:
                try:self.window.after_cancel(job)
                except tk.TclError:pass
                setattr(self,attr,None)

    def on_destroy(self,event):
        if event.widget==self.window:self.cancel_jobs()

    def close(self):
        self.cancel_jobs();self.window.destroy()

    def zoom(self,factor=1.0,reset=False):
        self.scale = 1.0 if reset else min(3.,max(.03,self.scale*factor))
        self.redraw()

    def fit(self):
        self.window.update_idletasks()
        width,height = self.logical_size
        self.scale = min(1.,max(.03,min(self.canvas.winfo_width()/max(1,width),
                                      self.canvas.winfo_height()/max(1,height))*.95))
        self.redraw();self.canvas.xview_moveto(0);self.canvas.yview_moveto(0)

    def redraw(self):
        if self.job is not None:
            self.window.after_cancel(self.job);self.job=None
        self.canvas.delete('all')
        self.edge_items = {}
        self.node_shapes = {}
        self.saved_styles = {}
        self.selected_edge = None
        filtered = filter_cross_tree_edges(self.nodes,self.edges,self.invocation_roots(),self.filter_target)
        visible_edges = [e for e in filtered if self.show_cross.get() or e[2] not in ('requires','excludes')]
        count = sum(e[2] in ('requires','excludes') for e in visible_edges)
        if self.filter_target is not None and not self.invocation_roots():
            self.status.configure(text='Choose invocation features first; excludes only')
        else:
            self.status.configure(text=f'{sum(n[0]=="feature" for n in self.nodes)} features | {count} cross-tree links')
        self.positions,self.routes,self.logical_size = diagram_routes(self.nodes,visible_edges,self.root_feature)
        self.bounds = (0,0,self.logical_size[0]*self.scale,self.logical_size[1]*self.scale)
        self.canvas.configure(scrollregion=self.bounds)
        # Node text and cardinality markers are always on top of edge crossings.
        self.work = iter([('edge',e) for e in visible_edges]+[('node',n) for n in self.nodes]
                         +[('marker',e) for e in visible_edges if e[2] in ('mandatory','optional')])
        self.draw_batch()

    def draw_batch(self):
        self.job = None
        for _ in range(100):
            try:kind,value = next(self.work)
            except StopIteration:return
            if kind=='edge':self.draw_edge(*value)
            elif kind=='node':self.draw_node(value)
            else:self.draw_marker(*value)
        self.job = self.window.after(1,self.draw_batch)

    def edge_color(self,edge):
        if edge in self.changed_edges:return '#c62828'
        return {'requires':'#2463a6','excludes':'#7542a3'}.get(edge[2],'#4e5861')

    def draw_edge(self,source,target,relation):
        edge = (source,target,relation)
        if relation == 'group':
            return  # The attached triangle supplies this connection.
        points = self.routes[edge]
        coords = [v*self.scale for point in points for v in point]
        width = max(1.2,1.7*self.scale)
        cross = relation in ('requires','excludes')
        if cross:
            # The upper edge masks a short gap in any lower crossing edge.
            self.canvas.create_line(*coords,fill='#fafafa',width=width+4,joinstyle=tk.ROUND,
                                    tags=('crossing_bridge',))
        options = dict(fill=self.edge_color(edge),width=width,joinstyle=tk.ROUND,
                       tags=('relationship',relation+'_relationship',
                             'adapted_relationship' if edge in self.changed_edges else 'baseline_relationship'))
        if cross:
            options.update(dash=(7,4),arrow=tk.BOTH if relation=='excludes' else tk.LAST,
                           arrowshape=(9,11,4))
        item = self.canvas.create_line(*coords,**options)
        if cross:
            self.edge_items[item] = edge

    def draw_node(self,key):
        data = self.nodes[key];x,y = self.positions[key];s=self.scale
        changed = key in self.changed_nodes
        active = key[0]=='feature' and key[1] in self.active_features
        outline = '#c62828' if changed else '#2e7d32' if active else '#47627a'
        fill = '#c8e6c9' if active else '#e1effa'
        tags = ('model_node','adapted_feature' if changed and key[0]=='feature' else 'baseline_node')
        if data['kind']=='group':
            filled = key[1]=='xor'
            sibling_groups = self.group_counts.get(key[2], 1)
            half_width = 42 if sibling_groups > 1 else 60
            self.canvas.create_polygon(x*s,(y-25)*s,(x+half_width)*s,(y+25)*s,(x-half_width)*s,(y+25)*s,
                fill=('#c62828' if changed else '#111111') if filled else self.canvas.cget('background'),
                outline='#c62828' if changed else '#111111',width=max(1.4,1.8*s),
                tags=tags+('xor_triangle' if filled else 'or_triangle',))
        else:
            shape = self.canvas.create_rectangle((x-112)*s,(y-23)*s,(x+112)*s,(y+23)*s,
                                         fill=fill,outline=outline,width=2 if changed else 1,tags=tags)
            self.node_shapes[key] = shape
            self.canvas.create_text(x*s,y*s,text=data['label'],width=210*s,
                                    fill='#c62828' if changed else '#1b5e20' if active else '#172331',
                                    font=('Arial',max(6,round(10*s))),tags=tags)

    def pointer_press(self,event):
        self.canvas.scan_mark(event.x,event.y)
        x,y=self.canvas.canvasx(event.x),self.canvas.canvasy(event.y)
        hits=self.canvas.find_overlapping(x-4,y-4,x+4,y+4)
        edge=next((self.edge_items[item] for item in reversed(hits) if item in self.edge_items),None)
        self.select_relationship(edge)

    def select_relationship(self,edge=None):
        for item,options in self.saved_styles.items():
            self.canvas.itemconfigure(item,**options)
        self.saved_styles={}
        self.selected_edge=edge
        if edge is None:
            self.status.configure(text='Click a dashed arrow to trace its source and target')
            return
        for item,other in self.edge_items.items():
            self.saved_styles[item]={name:self.canvas.itemcget(item,name) for name in ('fill','width')}
            self.canvas.itemconfigure(item,fill='#e65100' if other==edge else '#c4cbd2',
                                      width=max(2.8,3*self.scale) if other==edge else 1)
            if other==edge:self.canvas.tag_raise(item)
        for node,color in ((edge[0],'#1b7a39'),(edge[1],'#e65100')):
            item=self.node_shapes.get(node)
            if item:
                if item not in self.saved_styles:
                    self.saved_styles[item]={name:self.canvas.itemcget(item,name) for name in ('outline','width')}
                self.canvas.itemconfigure(item,outline=color,width=3)
        self.status.configure(text=f'{edge[0][1]} {edge[2]} {edge[1][1]}')

    def draw_marker(self,source,target,relation):
        x,y = self.positions[target];s=self.scale
        radius = max(4.,7*s)
        cx,cy = x*s,(y-23)*s-radius
        self.canvas.create_oval(cx-radius,cy-radius,cx+radius,cy+radius,
            fill='#111111' if relation=='mandatory' else self.canvas.cget('background'),
            outline=self.edge_color((source,target,relation)),width=max(1.4,1.8*s),
            tags=('cardinality',relation+'_circle'))

    def find(self):
        query = self.search.get().strip().casefold()
        matches = [n for n in self.nodes if n[0]=='feature' and n[1].casefold()==query]
        if not matches:
            self.status.configure(text='Feature not found');return
        x,y = self.positions[matches[0]];width,height = self.bounds[2:]
        self.canvas.xview_moveto(max(0,(x*self.scale-self.canvas.winfo_width()/2)/max(1,width)))
        self.canvas.yview_moveto(max(0,(y*self.scale-self.canvas.winfo_height()/2)/max(1,height)))
        self.status.configure(text=matches[0][1])
