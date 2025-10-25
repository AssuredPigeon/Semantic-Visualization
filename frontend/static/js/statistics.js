// ===========================
// STATISTICS MODULE
// ===========================

class GSGPStatistics {
    constructor(vizInstance) {
        this.viz = vizInstance;
        this.statsCache = {};
        console.log("\n=== GSGPStatistics Initialized ===");
    }

    /**
     * Get fitness evolution over generations
     */
    getFitnessEvolution() {
        if (this.statsCache.fitnessEvolution) {
            return this.statsCache.fitnessEvolution;
        }

        const activeViz = this.viz.getActiveVisualization();
        if (!activeViz || !activeViz.trainValues) {
            console.log("Cannot get fitness evolution: missing training data");
            return null;
        }

        const genData = {};
        
        for (let i = 0; i < activeViz.generations.length; i++) {
            const gen = activeViz.generations[i];
            const train = activeViz.trainValues[i];
            
            if (gen < 0 || train === null || isNaN(train)) continue;
            
            if (!genData[gen]) {
                genData[gen] = [];
            }
            genData[gen].push(train);
        }

        const result = {
            generation: [],
            bestFitness: [],
            meanFitness: [],
            worstFitness: []
        };

        for (const gen in genData) {
            const values = genData[gen];
            result.generation.push(parseInt(gen));
            result.bestFitness.push(Math.min(...values));
            result.meanFitness.push(values.reduce((a, b) => a + b, 0) / values.length);
            result.worstFitness.push(Math.max(...values));
        }

        this.statsCache.fitnessEvolution = result;
        return result;
    }

    /**
     * Calculate convergence metrics
     */
    getConvergenceMetrics() {
        const evolution = this.getFitnessEvolution();
        if (!evolution) return null;

        try {
            const bestFitness = evolution.bestFitness;
            const generations = evolution.generation;
            
            const bestGenIdx = bestFitness.indexOf(Math.min(...bestFitness));
            const bestGeneration = generations[bestGenIdx];
            const stagnation = generations.length - bestGenIdx - 1;

            const initialFitness = bestFitness[0];
            const finalFitness = bestFitness[bestFitness.length - 1];
            
            const convergenceRate = initialFitness > 0 ? 
                (initialFitness - finalFitness) / initialFitness : 0;

            return {
                bestGeneration: bestGeneration,
                generationsNoImprovement: stagnation,
                convergenceRate: convergenceRate
            };
        } catch (error) {
            console.error("Error in getConvergenceMetrics:", error);
            return null;
        }
    }

    /**
     * Get train/test evolution
     */
    getTrainTestEvolution() {
        if (this.statsCache.trainTestEvolution) {
            return this.statsCache.trainTestEvolution;
        }

        const activeViz = this.viz.getActiveVisualization();
        if (!activeViz || !activeViz.trainValues || !activeViz.testValues) {
            return null;
        }

        const genData = {};
        
        for (let i = 0; i < activeViz.generations.length; i++) {
            const gen = activeViz.generations[i];
            const train = activeViz.trainValues[i];
            const test = activeViz.testValues[i];
            
            if (gen < 0 || train === null || test === null) continue;
            
            if (!genData[gen]) {
                genData[gen] = { train: [], test: [] };
            }
            genData[gen].train.push(train);
            genData[gen].test.push(test);
        }

        const result = {
            generation: [],
            trainFitness: [],
            testFitness: []
        };

        for (const gen in genData) {
            result.generation.push(parseInt(gen));
            result.trainFitness.push(Math.min(...genData[gen].train));
            result.testFitness.push(Math.min(...genData[gen].test));
        }

        this.statsCache.trainTestEvolution = result;
        return result;
    }

    /**
     * Calculate generalization metrics
     */
    getGeneralizationMetrics() {
        const evolution = this.getTrainTestEvolution();
        if (!evolution) return null;

        try {
            const trainFitness = evolution.trainFitness;
            const testFitness = evolution.testFitness;
            
            const trainMean = trainFitness.reduce((a, b) => a + b, 0) / trainFitness.length;
            const testMean = testFitness.reduce((a, b) => a + b, 0) / testFitness.length;
            
            const scaleRatio = Math.max(trainMean, testMean) / (Math.min(trainMean, testMean) + 1e-10);
            
            let gap;
            if (scaleRatio > 10) {
                // Different scales - normalize
                const trainRange = Math.max(...trainFitness) - Math.min(...trainFitness);
                const testRange = Math.max(...testFitness) - Math.min(...testFitness);
                
                const trainNorm = trainFitness.map(v => (v - Math.min(...trainFitness)) / (trainRange + 1e-10));
                const testNorm = testFitness.map(v => (v - Math.min(...testFitness)) / (testRange + 1e-10));
                
                const bestTrainIdx = trainNorm.indexOf(Math.min(...trainNorm));
                gap = Math.abs(testNorm[bestTrainIdx] - trainNorm[bestTrainIdx]);
            } else {
                // Similar scales
                const bestTrainIdx = trainFitness.indexOf(Math.min(...trainFitness));
                const bestTrain = trainFitness[bestTrainIdx];
                const correspondingTest = testFitness[bestTrainIdx];
                
                gap = Math.abs(correspondingTest - bestTrain) / (Math.abs(bestTrain) + 1e-10);
            }
            
            const overfittingThreshold = scaleRatio > 10 ? 0.20 : 0.15;
            const overfitting = gap > overfittingThreshold;
            
            return {
                bestTestFitness: Math.min(...testFitness),
                bestTrainFitness: Math.min(...trainFitness),
                generalizationGap: gap,
                overfittingDetected: overfitting,
                scaleRatio: scaleRatio,
                differentScales: scaleRatio > 10
            };
        } catch (error) {
            console.error("Error in getGeneralizationMetrics:", error);
            return null;
        }
    }

    /**
     * Get size evolution
     */
    getSizeEvolution() {
        if (this.statsCache.sizeEvolution) {
            return this.statsCache.sizeEvolution;
        }

        const activeViz = this.viz.getActiveVisualization();
        if (!activeViz || !activeViz.sizeValues) {
            return null;
        }

        const genData = {};
        
        for (let i = 0; i < activeViz.generations.length; i++) {
            const gen = activeViz.generations[i];
            const size = activeViz.sizeValues[i];
            
            if (gen < 0 || size === null || isNaN(size)) continue;
            
            if (!genData[gen]) {
                genData[gen] = [];
            }
            genData[gen].push(size);
        }

        const result = {
            generation: [],
            meanSize: [],
            minSize: [],
            maxSize: []
        };

        for (const gen in genData) {
            const values = genData[gen];
            result.generation.push(parseInt(gen));
            result.meanSize.push(values.reduce((a, b) => a + b, 0) / values.length);
            result.minSize.push(Math.min(...values));
            result.maxSize.push(Math.max(...values));
        }

        this.statsCache.sizeEvolution = result;
        return result;
    }

    /**
     * Get complexity metrics
     */
    getComplexityMetrics() {
        const activeViz = this.viz.getActiveVisualization();
        if (!activeViz || !activeViz.sizeValues) {
            return null;
        }

        const validSizes = activeViz.sizeValues.filter(s => s !== null && !isNaN(s));
        
        if (validSizes.length === 0) return null;

        const mean = validSizes.reduce((a, b) => a + b, 0) / validSizes.length;
        const variance = validSizes.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / validSizes.length;
        const stdDev = Math.sqrt(variance);

        let bestModelSize = null;
        if (activeViz.isBestValues) {
            for (let i = activeViz.isBestValues.length - 1; i >= 0; i--) {
                if (activeViz.isBestValues[i] === 1 && activeViz.sizeValues[i] !== null) {
                    bestModelSize = activeViz.sizeValues[i];
                    break;
                }
            }
        }

        // Calculate correlation
        let correlation = null;
        if (activeViz.trainValues) {
            const pairs = [];
            for (let i = 0; i < activeViz.sizeValues.length; i++) {
                if (activeViz.sizeValues[i] !== null && activeViz.trainValues[i] !== null) {
                    pairs.push([activeViz.sizeValues[i], activeViz.trainValues[i]]);
                }
            }
            
            if (pairs.length > 1) {
                correlation = this._calculateCorrelation(pairs);
            }
        }

        return {
            minSize: Math.min(...validSizes),
            maxSize: Math.max(...validSizes),
            meanSize: mean,
            stdSize: stdDev,
            bestModelSize: bestModelSize,
            sizeFitnessCorrelation: correlation
        };
    }

    _calculateCorrelation(pairs) {
        const n = pairs.length;
        const sumX = pairs.reduce((sum, p) => sum + p[0], 0);
        const sumY = pairs.reduce((sum, p) => sum + p[1], 0);
        const sumXY = pairs.reduce((sum, p) => sum + p[0] * p[1], 0);
        const sumX2 = pairs.reduce((sum, p) => sum + p[0] * p[0], 0);
        const sumY2 = pairs.reduce((sum, p) => sum + p[1] * p[1], 0);
        
        const numerator = n * sumXY - sumX * sumY;
        const denominator = Math.sqrt((n * sumX2 - sumX * sumX) * (n * sumY2 - sumY * sumY));
        
        return denominator !== 0 ? numerator / denominator : 0;
    }

    /**
     * Create convergence chart
     */
    createConvergenceChart() {
        const evolution = this.getFitnessEvolution();
        if (!evolution) {
            console.log("Cannot create convergence chart: no evolution data");
            return null;
        }

        const activeViz = this.viz.getActiveVisualization();
        const colorsMap = {};
        
        if (activeViz && activeViz.colors && activeViz.generations) {
            for (let i = 0; i < activeViz.generations.length; i++) {
                const gen = activeViz.generations[i];
                if (gen >= 0 && i < activeViz.colors.length) {
                    colorsMap[gen] = activeViz.colors[i];
                }
            }
        }

        const pointColors = evolution.generation.map(g => colorsMap[g] || '#10b981');

        const trace1 = {
            x: evolution.generation,
            y: evolution.bestFitness,
            mode: 'lines+markers',
            name: 'Best Fitness',
            line: { color: '#10b981', width: 3 },
            marker: { 
                size: 6, 
                color: pointColors
            }
        };

        const trace2 = {
            x: evolution.generation,
            y: evolution.meanFitness,
            mode: 'lines',
            name: 'Mean Fitness',
            line: { color: '#818cf8', width: 2, dash: 'dash' },
            opacity: 0.6
        };

        return {
            data: [trace1, trace2],
            layout: {
                title: 'Fitness Convergence',
                xaxis: {
                    title: 'Generation',
                    gridcolor: 'rgba(255,255,255,0.1)',
                    color: 'white'
                },
                yaxis: {
                    title: 'Fitness',
                    gridcolor: 'rgba(255,255,255,0.1)',
                    color: 'white'
                },
                paper_bgcolor: 'rgba(0,0,0,0)',
                plot_bgcolor: 'rgba(0,0,0,0)',
                font: { color: 'white' },
                hovermode: 'x unified',
                legend: {
                    orientation: 'h',
                    yanchor: 'bottom',
                    y: 1.02,
                    xanchor: 'right',
                    x: 1
                },
                height: 500
            }
        };
    }

    /**
     * Create generalization chart
     */
    createGeneralizationChart() {
        const evolution = this.getTrainTestEvolution();
        if (!evolution) return null;

        const trace1 = {
            x: evolution.generation,
            y: evolution.trainFitness,
            mode: 'lines+markers',
            name: 'Training',
            line: { color: '#10b981', width: 2 },
            marker: { size: 5 }
        };

        const trace2 = {
            x: evolution.generation,
            y: evolution.testFitness,
            mode: 'lines+markers',
            name: 'Validation',
            line: { color: '#f59e0b', width: 2 },
            marker: { size: 5 },
            fill: 'tonexty',
            fillcolor: 'rgba(245, 158, 11, 0.1)'
        };

        return {
            data: [trace1, trace2],
            layout: {
                title: 'Training vs Validation Fitness',
                xaxis: {
                    title: 'Generation',
                    gridcolor: 'rgba(255,255,255,0.1)',
                    color: 'white'
                },
                yaxis: {
                    title: 'Fitness',
                    gridcolor: 'rgba(255,255,255,0.1)',
                    color: 'white'
                },
                paper_bgcolor: 'rgba(0,0,0,0)',
                plot_bgcolor: 'rgba(0,0,0,0)',
                font: { color: 'white' },
                hovermode: 'x unified'
            }
        };
    }

    /**
     * Create size evolution chart
     */
    createSizeEvolutionChart() {
        const evolution = this.getSizeEvolution();
        if (!evolution) return null;

        const trace = {
            x: evolution.generation,
            y: evolution.meanSize,
            mode: 'lines',
            name: 'Mean Size',
            line: { color: '#818cf8', width: 2 },
            fill: 'tozeroy',
            fillcolor: 'rgba(129, 140, 248, 0.2)'
        };

        return {
            data: [trace],
            layout: {
                title: 'Model Size Evolution',
                xaxis: {
                    title: 'Generation',
                    gridcolor: 'rgba(255,255,255,0.1)',
                    color: 'white'
                },
                yaxis: {
                    title: 'Size (nodes)',
                    gridcolor: 'rgba(255,255,255,0.1)',
                    color: 'white'
                },
                paper_bgcolor: 'rgba(0,0,0,0)',
                plot_bgcolor: 'rgba(0,0,0,0)',
                font: { color: 'white' },
                hovermode: 'x unified'
            }
        };
    }

    /**
     * Create size vs fitness scatter
     */
    createSizeFitnessScatter() {
        const activeViz = this.viz.getActiveVisualization();
        if (!activeViz || !activeViz.sizeValues || !activeViz.trainValues) {
            return null;
        }

        const x = [], y = [], colors = [], text = [];
        
        for (let i = 0; i < activeViz.sizeValues.length; i++) {
            if (activeViz.sizeValues[i] !== null && activeViz.trainValues[i] !== null) {
                x.push(activeViz.sizeValues[i]);
                y.push(activeViz.trainValues[i]);
                colors.push(activeViz.generations[i]);
                text.push(`Gen: ${activeViz.generations[i]}`);
            }
        }

        const trace = {
            x: x,
            y: y,
            mode: 'markers',
            marker: {
                size: 10,
                color: colors,
                colorscale: 'Viridis',
                showscale: true,
                colorbar: { title: 'Generation' },
                opacity: 0.7
            },
            text: text,
            hovertemplate: '<b>Size:</b> %{x}<br><b>Fitness:</b> %{y:.4f}<br>%{text}<extra></extra>'
        };

        return {
            data: [trace],
            layout: {
                title: 'Size vs Fitness Relationship',
                xaxis: {
                    title: 'Model Size (nodes)',
                    gridcolor: 'rgba(255,255,255,0.1)',
                    color: 'white'
                },
                yaxis: {
                    title: 'Fitness',
                    gridcolor: 'rgba(255,255,255,0.1)',
                    color: 'white'
                },
                paper_bgcolor: 'rgba(0,0,0,0)',
                plot_bgcolor: 'rgba(0,0,0,0)',
                font: { color: 'white' }
            }
        };
    }
}

// Export for use in other files
if (typeof module !== 'undefined' && module.exports) {
    module.exports = GSGPStatistics;
}